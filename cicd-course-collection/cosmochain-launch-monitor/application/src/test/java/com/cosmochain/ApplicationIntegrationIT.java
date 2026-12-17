package com.cosmochain;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

import org.junit.jupiter.api.AfterEach;
import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import com.cosmochain.support.InMemoryLaunchRepository;
import com.cosmochain.support.Launch;
import com.cosmochain.support.Notifier;
import com.cosmochain.support.RateLimitException;
import com.cosmochain.support.RealHttpGateway;
import com.cosmochain.support.UpcomingLaunchClient;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

/**
 * Integration tests: real {@link RealHttpGateway} against an embedded HTTP server, real
 * {@link ProviderLaunchApiClient} parsing, real {@link InMemoryLaunchRepository} and the
 * {@link LaunchUpdateService} workflow. No mocks are used here.
 */
@DisplayName("Integration: HTTP client, parsing, repository and workflow")
class ApplicationIntegrationIT {
    private static final String SCHEDULE_V1 =
        "{\"results\":[{\"id\":\"sched-1\",\"name\":\"Schedule Mission\",\"net\":\"2026-10-01T10:00:00Z\"}]}";
    private static final String SCHEDULE_V2_SLIPPED =
        "{\"results\":[{\"id\":\"sched-1\",\"name\":\"Schedule Mission\",\"net\":\"2026-10-03T10:00:00Z\"}]}";
    private static final String SCHEDULE_V3_NEW_MISSION =
        "{\"results\":[{\"id\":\"sched-2\",\"name\":\"Next Mission\",\"net\":\"2026-11-01T10:00:00Z\"}]}";

    private HttpServer server;
    private String baseUrl;
    private final AtomicReference<String> schedulePayload = new AtomicReference<>(SCHEDULE_V1);
    private final AtomicReference<String> lastScheduleQuery = new AtomicReference<>();

    /**
     * Starts an embedded HTTP server with deterministic test endpoints.
     *
     * @throws IOException when server startup fails.
     */
    @BeforeEach
    void startServer() throws IOException {
        server = HttpServer.create(new InetSocketAddress(0), 0);

        server.createContext("/spacex", exchange ->
            sendJson(
                exchange,
                200,
                "{\"results\":[{\"id\":\"spx-1\",\"name\":\"Falcon Integration\",\"date_utc\":\"2026-03-15T12:00:00Z\",\"flight_number\":99,\"details\":\"SpaceX detail\"}]}"
            )
        );

        server.createContext("/nasa-array", exchange ->
            sendJson(
                exchange,
                200,
                "[{\"id\":\"nasa-1\",\"name\":\"Artemis Integration\",\"window_start\":\"2026-06-01T11:00:00+01:00\",\"mission\":{\"description\":\"Line 1\\nLine 2??   detail\"}}]"
            )
        );

        server.createContext("/throttled", exchange -> {
            exchange.getResponseHeaders().add("Retry-After", "8");
            sendText(exchange, 429, "Expected available in 8 seconds");
        });

        server.createContext("/invalid", exchange ->
            sendJson(
                exchange,
                200,
                "{\"results\":[{\"name\":\"Missing Id\",\"date_utc\":\"2026-06-01T11:00:00Z\"},{\"id\":\"missing-date\",\"name\":\"Missing Date\"}]}"
            )
        );

        server.createContext("/server-error-empty", exchange -> sendNoBody(exchange, 500));

        server.createContext("/schedule", exchange -> {
            lastScheduleQuery.set(exchange.getRequestURI().getQuery());
            sendJson(exchange, 200, schedulePayload.get());
        });

        server.start();
        baseUrl = "http://localhost:" + server.getAddress().getPort();
    }

    /**
     * Stops the embedded HTTP server after each test.
     */
    @AfterEach
    void stopServer() {
        if (server != null) {
            server.stop(0);
        }
    }

    /**
     * Verifies parsing of results-wrapper payloads through real HTTP calls.
     *
     * @throws Exception when the integration flow fails.
     */
    @Test
    @DisplayName("Parses a {results:[...]} payload fetched over real HTTP")
    void parsesLaunchFromResultsPayload() throws Exception {
        ProviderLaunchApiClient client = new ProviderLaunchApiClient("SpaceX", new RealHttpGateway(), baseUrl + "/spacex");
        List<Launch> launches = client.fetchUpcomingLaunches(1);
        Launch launch = launches.isEmpty() ? null : launches.get(0);

        assertNotNull(launch, "expected one parsed launch");
        assertAll(
            () -> assertEquals(1, launches.size()),
            () -> assertEquals("spx-1", launch.id),
            () -> assertEquals("Falcon Integration", launch.name),
            () -> assertEquals("2026-03-15T12:00:00Z", launch.dateUtc),
            () -> assertEquals("99", launch.flightNumber),
            () -> assertEquals("SpaceX detail", launch.details)
        );
    }

    /**
     * Verifies parsing of top-level array payloads and field fallback behavior.
     *
     * @throws Exception when the integration flow fails.
     */
    @Test
    @DisplayName("Parses a top-level array, using window_start and mission.description fallbacks")
    void parsesTopLevelArrayPayloadWithFallbackFields() throws Exception {
        ProviderLaunchApiClient client = new ProviderLaunchApiClient("NASA", new RealHttpGateway(), baseUrl + "/nasa-array");
        List<Launch> launches = client.fetchUpcomingLaunches(1);
        Launch launch = launches.isEmpty() ? null : launches.get(0);

        assertNotNull(launch, "expected one parsed launch");
        assertAll(
            () -> assertEquals("nasa-1", launch.id),
            () -> assertEquals("Artemis Integration", launch.name),
            () -> assertEquals("2026-06-01T11:00:00+01:00", launch.dateUtc),
            () -> assertNull(launch.flightNumber),
            () -> assertEquals("Line 1\nLine 2 detail", launch.details)
        );
    }

    /**
     * Verifies HTTP 429 responses are mapped to RateLimitException.
     */
    @Test
    @DisplayName("HTTP 429 becomes a RateLimitException carrying the Retry-After value")
    void propagatesRateLimitFrom429Response() {
        ProviderLaunchApiClient client = new ProviderLaunchApiClient("SpaceX", new RealHttpGateway(), baseUrl + "/throttled");

        RateLimitException first = assertThrows(RateLimitException.class, () -> client.fetchUpcomingLaunches(1));
        // The gateway remembers the throttle window and does not hit the server again right away.
        RateLimitException second = assertThrows(RateLimitException.class, () -> client.fetchUpcomingLaunches(1));

        assertAll(
            () -> assertEquals(8, first.getRetryAfterSeconds()),
            () -> assertTrue(first.getMessage().contains("8 seconds"), first.getMessage()),
            () -> assertTrue(second.getRetryAfterSeconds() > 0 && second.getRetryAfterSeconds() <= 8)
        );
    }

    /**
     * Verifies objects with missing required fields are filtered out.
     *
     * @throws Exception when the integration flow fails.
     */
    @Test
    @DisplayName("Objects missing id or date are ignored")
    void ignoresObjectsMissingRequiredLaunchFields() throws Exception {
        ProviderLaunchApiClient client = new ProviderLaunchApiClient("NASA", new RealHttpGateway(), baseUrl + "/invalid");
        List<Launch> launches = client.fetchUpcomingLaunches(3);

        assertTrue(launches.isEmpty(), "invalid launch objects must be dropped, got " + launches.size());
    }

    /**
     * Verifies empty HTTP error responses produce a normal IOException instead of a null-stream failure.
     */
    @Test
    @DisplayName("HTTP 500 without a body becomes a plain IOException (not a rate limit, not an NPE)")
    void handlesHttpErrorResponseWithoutBody() {
        ProviderLaunchApiClient client =
            new ProviderLaunchApiClient("NASA", new RealHttpGateway(), baseUrl + "/server-error-empty");

        Exception error = assertThrows(Exception.class, () -> client.fetchUpcomingLaunches(1));

        assertAll(
            () -> assertInstanceOf(IOException.class, error),
            () -> assertFalse(error instanceof RateLimitException),
            () -> assertTrue(error.getMessage().startsWith("HTTP error: 500"), error.getMessage())
        );
    }

    /**
     * Verifies end-to-end workflow behavior with real components and provider failure isolation.
     */
    @Test
    @DisplayName("Workflow skips a broken provider, then stores and notifies the healthy one")
    void workflowContinuesAndPersistsWithRealComponents() {
        InMemoryLaunchRepository repo = new InMemoryLaunchRepository();
        RecordingNotifier notifier = new RecordingNotifier();

        UpcomingLaunchClient brokenProvider = new UpcomingLaunchClient() {
            /**
             * Returns no launches for this simulated provider.
             *
             * @param limit requested launch count.
             * @return empty launch list.
             */
            @Override
            public List<Launch> fetchUpcomingLaunches(int limit) {
                return List.of();
            }

            /**
             * Throws an error to simulate provider metadata failure.
             *
             * @return never returns.
             */
            @Override
            public String getProviderName() {
                throw new RuntimeException("broken metadata");
            }
        };

        UpcomingLaunchClient healthyProvider = new UpcomingLaunchClient() {
            /**
             * Returns a deterministic launch fixture for integration assertions.
             *
             * @param limit requested launch count.
             * @return one launch fixture.
             */
            @Override
            public List<Launch> fetchUpcomingLaunches(int limit) {
                return List.of(new Launch("mission-1", "Mission", "2026-08-01T09:00:00Z", "7", "detail"));
            }

            /**
             * Returns a stable provider name used as repository key.
             *
             * @return provider name.
             */
            @Override
            public String getProviderName() {
                return "IntegrationProvider";
            }
        };

        LaunchUpdateService service = new LaunchUpdateService(List.of(brokenProvider, healthyProvider), repo, notifier);
        service.checkForUpdatesAcrossProviders();

        Launch stored = repo.getLastSeen("IntegrationProvider");
        assertNotNull(stored, "healthy provider's launch must be persisted");
        assertAll(
            () -> assertEquals("mission-1", stored.id),
            () -> assertEquals(List.of("IntegrationProvider|NEW|mission-1"), notifier.messages)
        );
    }

    /**
     * Verifies the full HTTP-to-notification pipeline over several polling rounds.
     */
    @Test
    @DisplayName("Polling over HTTP: NEW, then silence when unchanged, DATE_CHANGED, then NEW for a new id")
    void httpPollingDetectsNewUnchangedDateChangedAndReplacedLaunches() {
        InMemoryLaunchRepository repo = new InMemoryLaunchRepository();
        RecordingNotifier notifier = new RecordingNotifier();
        ProviderLaunchApiClient client =
            new ProviderLaunchApiClient("Schedule", new RealHttpGateway(), baseUrl + "/schedule?limit=3&ordering=net");
        LaunchUpdateService service = new LaunchUpdateService(List.of(client), repo, notifier);

        service.checkForUpdatesAcrossProviders();
        String queryUsed = lastScheduleQuery.get();
        service.checkForUpdatesAcrossProviders();
        schedulePayload.set(SCHEDULE_V2_SLIPPED);
        service.checkForUpdatesAcrossProviders();
        schedulePayload.set(SCHEDULE_V3_NEW_MISSION);
        service.checkForUpdatesAcrossProviders();

        assertAll(
            () -> assertEquals("limit=1&ordering=net", queryUsed, "fetchNextLaunch must request a single item"),
            () -> assertEquals(
                List.of("Schedule|NEW|sched-1", "Schedule|DATE_CHANGED|sched-1", "Schedule|NEW|sched-2"),
                notifier.messages
            ),
            () -> assertEquals("sched-2", repo.getLastSeen("Schedule").id),
            () -> assertEquals("2026-11-01T10:00:00Z", repo.getLastSeen("Schedule").dateUtc)
        );
    }

    /**
     * Verifies a throttled provider does not stop a healthy HTTP provider in the same round.
     */
    @Test
    @DisplayName("A throttled HTTP provider does not block the next provider in the same round")
    void throttledProviderDoesNotBlockOtherHttpProvider() {
        InMemoryLaunchRepository repo = new InMemoryLaunchRepository();
        RecordingNotifier notifier = new RecordingNotifier();
        RealHttpGateway http = new RealHttpGateway();
        List<UpcomingLaunchClient> providers = List.of(
            new ProviderLaunchApiClient("Throttled", http, baseUrl + "/throttled"),
            new ProviderLaunchApiClient("SpaceX", http, baseUrl + "/spacex")
        );

        new LaunchUpdateService(providers, repo, notifier).checkForUpdatesAcrossProviders();

        assertAll(
            () -> assertNull(repo.getLastSeen("Throttled")),
            () -> assertEquals("spx-1", repo.getLastSeen("SpaceX").id),
            () -> assertEquals(List.of("SpaceX|NEW|spx-1"), notifier.messages)
        );
    }

    /**
     * Sends a JSON response from the embedded server.
     *
     * @param exchange current HTTP exchange.
     * @param status HTTP status code.
     * @param body response body.
     * @throws IOException when writing the response fails.
     */
    private static void sendJson(HttpExchange exchange, int status, String body) throws IOException {
        exchange.getResponseHeaders().set("Content-Type", "application/json");
        sendBody(exchange, status, body);
    }

    /**
     * Sends a text response from the embedded server.
     *
     * @param exchange current HTTP exchange.
     * @param status HTTP status code.
     * @param body response body.
     * @throws IOException when writing the response fails.
     */
    private static void sendText(HttpExchange exchange, int status, String body) throws IOException {
        exchange.getResponseHeaders().set("Content-Type", "text/plain");
        sendBody(exchange, status, body);
    }

    /**
     * Writes bytes to the HTTP response stream and closes the exchange.
     *
     * @param exchange current HTTP exchange.
     * @param status HTTP status code.
     * @param body response body.
     * @throws IOException when writing the response fails.
     */
    private static void sendBody(HttpExchange exchange, int status, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        exchange.sendResponseHeaders(status, bytes.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(bytes);
        } finally {
            exchange.close();
        }
    }

    /**
     * Sends a response with no body to exercise empty error-stream handling.
     *
     * @param exchange current HTTP exchange.
     * @param status HTTP status code.
     * @throws IOException when writing the response fails.
     */
    private static void sendNoBody(HttpExchange exchange, int status) throws IOException {
        exchange.sendResponseHeaders(status, -1);
        exchange.close();
    }

    private static final class RecordingNotifier implements Notifier {
        private final List<String> messages = new ArrayList<>();

        /**
         * Records notification data for later assertions.
         *
         * @param provider provider name.
         * @param changeType change classification.
         * @param launch launch payload.
         */
        @Override
        public void notify(String provider, String changeType, Launch launch) {
            messages.add(provider + "|" + changeType + "|" + launch.id);
        }
    }
}
