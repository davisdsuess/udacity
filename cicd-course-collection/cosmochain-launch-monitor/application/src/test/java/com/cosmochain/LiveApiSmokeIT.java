package com.cosmochain;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.abort;

import com.cosmochain.support.Launch;
import com.cosmochain.support.RateLimitException;
import com.cosmochain.support.RealHttpGateway;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

/**
 * Optional smoke test against the real Launch Library 2 API.
 *
 * <p>Excluded from the normal build. Run it with {@code mvn verify -Plive-api-smoke}. The public
 * API allows only a few anonymous requests per hour, so a rate-limit answer aborts (skips) the
 * test instead of failing it.
 */
@DisplayName("Live API smoke test (profile live-api-smoke)")
class LiveApiSmokeIT {
    /**
     * Fetches one real upcoming launch per provider and checks the parsed fields.
     *
     * @param provider provider label.
     * @param url provider endpoint.
     * @throws Exception when the request fails for any reason other than rate limiting.
     */
    @ParameterizedTest(name = "{0} returns a parseable upcoming launch")
    @CsvSource({
        "SpaceX, https://ll.thespacedevs.com/2.2.0/launch/upcoming/?lsp__name=SpaceX&limit=3&ordering=net&format=json",
        "NASA, https://ll.thespacedevs.com/2.2.0/launch/upcoming/?lsp__name=NASA&limit=3&ordering=net&format=json"
    })
    void fetchesAndParsesRealUpcomingLaunch(String provider, String url) throws Exception {
        ProviderLaunchApiClient client = new ProviderLaunchApiClient(provider, new RealHttpGateway(), url);

        List<Launch> launches;
        try {
            launches = client.fetchUpcomingLaunches(1);
        } catch (RateLimitException e) {
            abort("Live API rate limited, retry in " + e.getRetryAfterSeconds() + " s");
            return;
        }

        assertFalse(launches.isEmpty(), provider + " returned no upcoming launch");
        Launch launch = launches.get(0);
        String formatted = LaunchDetailsFormatter.formatLaunchDetails(provider, launch);
        assertAll(
            () -> assertNotNull(launch.id),
            () -> assertNotNull(launch.name),
            () -> assertTrue(launch.dateUtc.matches("\\d{4}-\\d{2}-\\d{2}T.*"), launch.dateUtc),
            () -> assertFalse(formatted.contains("null"), formatted)
        );
    }
}
