package com.cosmochain;

import java.util.List;
import java.util.Objects;

import com.cosmochain.support.Launch;
import com.cosmochain.support.LaunchRepository;
import com.cosmochain.support.Notifier;
import com.cosmochain.support.RateLimitException;
import com.cosmochain.support.UpcomingLaunchClient;

/**
 * Core workflow: polls every provider for its next launch, compares it with the last launch
 * seen for that provider and notifies the operations team about meaningful changes.
 *
 * <p>Classification rules:
 * <ul>
 *   <li>no launch stored yet for the provider: {@code NEW}</li>
 *   <li>different launch id than the stored one: {@code NEW}</li>
 *   <li>same id, different date: {@code DATE_CHANGED}</li>
 *   <li>same id and same date: no notification and no repository write</li>
 * </ul>
 * A failing provider (rate limit, network error, empty result, broken metadata) is logged and
 * skipped without touching the repository, so the remaining providers are still processed.
 */
public class LaunchUpdateService {
    private final List<UpcomingLaunchClient> providers;
    private final LaunchRepository repo;
    private final Notifier notifier;

    /**
     * Creates the update service.
     *
     * @param providers provider clients to poll, in the order they are checked.
     * @param repo store for the last launch seen per provider.
     * @param notifier sink for NEW and DATE_CHANGED notifications.
     */
    public LaunchUpdateService(List<UpcomingLaunchClient> providers, LaunchRepository repo, Notifier notifier) {
        this.providers = List.copyOf(providers);
        this.repo = repo;
        this.notifier = notifier;
    }

    /**
     * Checks every configured provider once. A failure in one provider never stops the loop.
     */
    public void checkForUpdatesAcrossProviders() {
        for (int i = 0; i < providers.size(); i++) {
            checkForUpdate(providers.get(i));
            if (i < providers.size() - 1) {
                System.out.println();
            }
        }
    }

    /**
     * Fetches the provider's next launch, classifies it against the stored launch, persists it
     * and sends a notification when it is new or its date changed.
     *
     * @param client provider client to check.
     */
    void checkForUpdate(UpcomingLaunchClient client) {
        String provider = resolveProviderName(client);
        if (provider == null) {
            return;
        }

        try {
            Launch next = client.fetchNextLaunch();
            Launch last = repo.getLastSeen(provider);

            if (last == null) {
                // First launch ever seen for this provider: remember it so the next poll can compare.
                repo.setLastSeen(provider, next);
                notifier.notify(provider, "NEW", next);
            } else if (!Objects.equals(last.id, next.id) || !Objects.equals(last.dateUtc, next.dateUtc)) {
                // A different id means another mission moved to the top of the schedule.
                String changeType = !Objects.equals(last.id, next.id) ? "NEW" : "DATE_CHANGED";
                repo.setLastSeen(provider, next);
                notifier.notify(provider, changeType, next);
            } else {
                System.out.println("No changes detected for " + provider + ".");
            }
        } catch (RateLimitException e) {
            System.out.printf(
                "Skipping %s: API throttled. Retry in %d seconds.%n",
                provider,
                e.getRetryAfterSeconds()
            );
        } catch (Exception e) {
            System.out.println("Error checking updates for " + provider + ": " + e.getMessage());
        }
    }

    /**
     * Reads the provider name defensively; a provider whose metadata fails is skipped.
     *
     * @param client provider client.
     * @return provider name, or {@code null} when it cannot be read.
     */
    private String resolveProviderName(UpcomingLaunchClient client) {
        try {
            return client.getProviderName();
        } catch (Exception e) {
            System.out.println("Error checking updates for provider metadata: " + e.getMessage());
            return null;
        }
    }
}
