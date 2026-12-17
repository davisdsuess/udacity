package com.cosmochain;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.verifyNoMoreInteractions;
import static org.mockito.Mockito.when;

import com.cosmochain.support.Launch;
import com.cosmochain.support.LaunchRepository;
import com.cosmochain.support.Notifier;
import com.cosmochain.support.RateLimitException;
import com.cosmochain.support.UpcomingLaunchClient;
import java.io.IOException;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InOrder;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

/**
 * Unit tests for {@link LaunchUpdateService}.
 *
 * <p>Every collaborator (provider client, repository, notifier) is a Mockito mock, so each test
 * checks only the change-detection and workflow logic of the service.
 */
@ExtendWith(MockitoExtension.class)
@DisplayName("LaunchUpdateService: change detection and provider workflow")
class CoreLogicAndWorkflowTest {
    @Mock
    private UpcomingLaunchClient client;

    @Mock
    private UpcomingLaunchClient failingProvider;

    @Mock
    private UpcomingLaunchClient healthyProvider;

    @Mock
    private LaunchRepository repo;

    @Mock
    private Notifier notifier;

    /**
     * Verifies that a first-seen launch is persisted and notified as NEW.
     */
    @Test
    @DisplayName("First-seen launch is persisted and notified as NEW")
    void firstSeenLaunchPersistsAndNotifiesNew() throws Exception {
        Launch next = launch("id-1", "2026-04-01T12:00:00Z");
        when(client.getProviderName()).thenReturn("SpaceX");
        when(client.fetchNextLaunch()).thenReturn(next);
        when(repo.getLastSeen("SpaceX")).thenReturn(null);

        service(client).checkForUpdatesAcrossProviders();

        InOrder order = inOrder(repo, notifier);
        order.verify(repo).getLastSeen("SpaceX");
        order.verify(repo).setLastSeen("SpaceX", next);
        order.verify(notifier).notify("SpaceX", "NEW", next);
        verifyNoMoreInteractions(repo, notifier);
    }

    /**
     * Verifies that a changed date on the same launch id is notified as DATE_CHANGED.
     */
    @Test
    @DisplayName("Same launch id with a new date is notified as DATE_CHANGED and persisted")
    void dateChangeNotifiesDateChangedAndPersists() throws Exception {
        Launch last = launch("id-1", "2026-04-01T12:00:00Z");
        Launch next = launch("id-1", "2026-04-01T15:00:00Z");
        when(client.getProviderName()).thenReturn("SpaceX");
        when(client.fetchNextLaunch()).thenReturn(next);
        when(repo.getLastSeen("SpaceX")).thenReturn(last);

        service(client).checkForUpdate(client);

        assertAll(
            () -> verify(notifier).notify("SpaceX", "DATE_CHANGED", next),
            () -> verify(notifier, never()).notify(anyString(), eq("NEW"), any()),
            () -> verify(repo).setLastSeen("SpaceX", next)
        );
    }

    /**
     * Verifies that a launch id change is classified as NEW.
     */
    @Test
    @DisplayName("Different launch id is treated as a NEW launch and persisted")
    void differentLaunchIdNotifiesNewAndPersists() throws Exception {
        Launch last = launch("id-1", "2026-04-01T12:00:00Z");
        Launch next = launch("id-2", "2026-04-01T12:00:00Z");
        when(client.getProviderName()).thenReturn("NASA");
        when(client.fetchNextLaunch()).thenReturn(next);
        when(repo.getLastSeen("NASA")).thenReturn(last);

        service(client).checkForUpdate(client);

        assertAll(
            () -> verify(notifier).notify("NASA", "NEW", next),
            () -> verify(notifier, never()).notify(anyString(), eq("DATE_CHANGED"), any()),
            () -> verify(repo).setLastSeen("NASA", next)
        );
    }

    /**
     * Verifies that unchanged launches do not write state or emit notifications.
     */
    @Test
    @DisplayName("Unchanged launch neither notifies nor writes to the repository")
    void unchangedLaunchDoesNotNotifyOrWrite() throws Exception {
        Launch unchanged = launch("id-1", "2026-04-01T12:00:00Z");
        Launch sameAgain = launch("id-1", "2026-04-01T12:00:00Z");
        when(client.getProviderName()).thenReturn("SpaceX");
        when(client.fetchNextLaunch()).thenReturn(sameAgain);
        when(repo.getLastSeen("SpaceX")).thenReturn(unchanged);

        service(client).checkForUpdate(client);

        assertAll(
            () -> verify(repo, never()).setLastSeen(anyString(), any()),
            () -> verifyNoInteractions(notifier)
        );
    }

    /**
     * Verifies that throttling errors produce no repository or notifier side effects.
     */
    @Test
    @DisplayName("Rate-limited provider causes no repository write and no notification")
    void rateLimitExceptionProducesNoRepoWriteOrNotify() throws Exception {
        when(client.getProviderName()).thenReturn("SpaceX");
        when(client.fetchNextLaunch()).thenThrow(new RateLimitException("throttled", 30));

        service(client).checkForUpdate(client);

        verifyNoInteractions(repo, notifier);
    }

    /**
     * Verifies empty provider results via the default fetchNextLaunch path are handled safely.
     */
    @Test
    @DisplayName("Empty provider result (default fetchNextLaunch path) has no side effects")
    void emptyUpcomingListThroughDefaultFetchNextLaunchPathHasNoSideEffects() {
        UpcomingLaunchClient emptyProvider = new UpcomingLaunchClient() {
            /**
             * Returns an empty result to trigger the default no-upcoming-launch path.
             *
             * @param limit requested launch count.
             * @return empty launch list.
             */
            @Override
            public List<Launch> fetchUpcomingLaunches(int limit) {
                return List.of();
            }

            /**
             * Returns a deterministic provider name for assertions.
             *
             * @return provider name.
             */
            @Override
            public String getProviderName() {
                return "EmptyProvider";
            }
        };

        new LaunchUpdateService(List.of(emptyProvider), repo, notifier).checkForUpdate(emptyProvider);

        verifyNoInteractions(repo, notifier);
    }

    /**
     * Verifies generic fetch exceptions are isolated and do not mutate state.
     */
    @Test
    @DisplayName("Generic fetch exception is caught and leaves state untouched")
    void providerExceptionDuringFetchIsIsolatedWithoutSideEffects() throws Exception {
        when(client.getProviderName()).thenReturn("NASA");
        when(client.fetchNextLaunch()).thenThrow(new IOException("connection reset"));

        service(client).checkForUpdatesAcrossProviders();

        verifyNoInteractions(repo, notifier);
    }

    /**
     * Verifies processing continues for remaining providers when one provider fails.
     */
    @Test
    @DisplayName("Healthy provider is still processed after another provider fails")
    void workflowContinuesWhenOneProviderFails() throws Exception {
        Launch next = launch("ok-1", "2026-04-20T00:00:00Z");
        when(failingProvider.getProviderName()).thenReturn("Failing");
        when(failingProvider.fetchNextLaunch()).thenThrow(new IOException("HTTP error: 503"));
        when(healthyProvider.getProviderName()).thenReturn("Healthy");
        when(healthyProvider.fetchNextLaunch()).thenReturn(next);
        when(repo.getLastSeen("Healthy")).thenReturn(null);

        service(failingProvider, healthyProvider).checkForUpdatesAcrossProviders();

        assertAll(
            () -> verify(healthyProvider).fetchNextLaunch(),
            () -> verify(repo).setLastSeen("Healthy", next),
            () -> verify(notifier).notify("Healthy", "NEW", next),
            () -> verify(repo, never()).setLastSeen(eq("Failing"), any()),
            () -> verify(notifier, never()).notify(eq("Failing"), anyString(), any())
        );
    }

    /**
     * Verifies every provider in the list is checked exactly once and in order.
     */
    @Test
    @DisplayName("Every provider is checked exactly once, in list order")
    void allProvidersAreCheckedInOrder() throws Exception {
        Launch first = launch("a-1", "2026-05-01T00:00:00Z");
        Launch second = launch("b-1", "2026-05-02T00:00:00Z");
        when(failingProvider.getProviderName()).thenReturn("First");
        when(failingProvider.fetchNextLaunch()).thenReturn(first);
        when(healthyProvider.getProviderName()).thenReturn("Second");
        when(healthyProvider.fetchNextLaunch()).thenReturn(second);

        service(failingProvider, healthyProvider).checkForUpdatesAcrossProviders();

        InOrder order = inOrder(notifier);
        order.verify(notifier).notify("First", "NEW", first);
        order.verify(notifier).notify("Second", "NEW", second);
        verify(failingProvider, times(1)).fetchNextLaunch();
        verify(healthyProvider, times(1)).fetchNextLaunch();
    }

    /**
     * Verifies a provider whose metadata cannot be read is skipped without fetching or side effects.
     */
    @Test
    @DisplayName("Provider with broken metadata is skipped without fetching")
    void providerWithBrokenMetadataIsSkipped() throws Exception {
        when(client.getProviderName()).thenThrow(new IllegalStateException("broken metadata"));

        service(client).checkForUpdatesAcrossProviders();

        verify(client, never()).fetchNextLaunch();
        verifyNoInteractions(repo, notifier);
    }

    /**
     * Verifies a provider failure on one check does not block detection on the next check.
     */
    @Test
    @DisplayName("Launch is reported as NEW once the provider recovers from a rate limit")
    void launchIsReportedAfterProviderRecovers() throws Exception {
        Launch next = launch("id-9", "2026-09-09T09:00:00Z");
        when(client.getProviderName()).thenReturn("SpaceX");
        when(client.fetchNextLaunch())
            .thenThrow(new RateLimitException("throttled", 5))
            .thenReturn(next);

        LaunchUpdateService service = service(client);
        service.checkForUpdatesAcrossProviders();
        service.checkForUpdatesAcrossProviders();

        verify(repo, times(1)).setLastSeen("SpaceX", next);
        verify(notifier, times(1)).notify("SpaceX", "NEW", next);
    }

    /**
     * Builds the service under test with mocked repository and notifier.
     *
     * @param providers provider clients to iterate.
     * @return service under test.
     */
    private LaunchUpdateService service(UpcomingLaunchClient... providers) {
        return new LaunchUpdateService(List.of(providers), repo, notifier);
    }

    /**
     * Creates a launch fixture used by multiple unit tests.
     *
     * @param id launch id.
     * @param dateUtc launch date-time.
     * @return launch fixture.
     */
    private static Launch launch(String id, String dateUtc) {
        return new Launch(id, "Mission", dateUtc, "7", "details");
    }
}
