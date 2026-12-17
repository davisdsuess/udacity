package com.cosmochain;

import java.util.List;
import java.util.Scanner;

import com.cosmochain.support.ConsoleNotifier;
import com.cosmochain.support.HttpGateway;
import com.cosmochain.support.InMemoryLaunchRepository;
import com.cosmochain.support.Launch;
import com.cosmochain.support.LaunchRepository;
import com.cosmochain.support.Notifier;
import com.cosmochain.support.RateLimitException;
import com.cosmochain.support.RealHttpGateway;
import com.cosmochain.support.UpcomingLaunchClient;

/**
 * Interactive CLI for the CosmoChain launch monitor.
 *
 * <p>Provider endpoints can be overridden with the environment variables {@code SPACEX_NEXT_URL}
 * and {@code NASA_NEXT_URL}; otherwise the public Launch Library 2 endpoints are used.
 */
public class App {
    private static final String DEFAULT_SPACEX_URL =
        "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?lsp__name=SpaceX&limit=3&ordering=net&format=json";
    private static final String DEFAULT_NASA_URL =
        "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?lsp__name=NASA&limit=3&ordering=net&format=json";

    private final List<UpcomingLaunchClient> providers;
    private final LaunchUpdateService launchService;

    /**
     * Wires the real HTTP gateway, console notifier and in-memory repository together.
     *
     * @param spacexUrl SpaceX upcoming-launches endpoint.
     * @param nasaUrl NASA upcoming-launches endpoint.
     */
    private App(String spacexUrl, String nasaUrl) {
        HttpGateway http = new RealHttpGateway();
        Notifier notifier = new ConsoleNotifier();
        LaunchRepository repo = new InMemoryLaunchRepository();
        this.providers = List.of(
            new ProviderLaunchApiClient("SpaceX", http, spacexUrl),
            new ProviderLaunchApiClient("NASA", http, nasaUrl)
        );
        this.launchService = new LaunchUpdateService(providers, repo, notifier);
    }

    /**
     * JVM entry point.
     *
     * @param args command-line arguments.
     */
    public static void main(String[] args) {
        start();
    }

    /**
     * Resolves the provider endpoints from the environment and runs the menu on standard input.
     */
    public static void start() {
        System.out.println("CosmoChain Notification Service");
        if (RealHttpGateway.isInsecureSslEnabled()) {
            System.out.println("WARNING: Insecure SSL mode is enabled for local testing.");
        }

        String spacexUrl = System.getenv().getOrDefault("SPACEX_NEXT_URL", DEFAULT_SPACEX_URL);
        String nasaUrl = System.getenv().getOrDefault("NASA_NEXT_URL", DEFAULT_NASA_URL);

        App app = new App(spacexUrl, nasaUrl);
        try (Scanner scanner = new Scanner(System.in)) {
            app.run(scanner);
        }
    }

    /**
     * Shows the menu until the user picks "Exit" or input ends.
     *
     * @param scanner source of menu choices.
     */
    private void run(Scanner scanner) {
        while (true) {
            System.out.println("\nMenu:");
            System.out.println("1) View next 3 upcoming launches (ALL providers)");
            System.out.println("2) Check for updates (ALL providers)");
            System.out.println("3) Exit");
            System.out.print("Select option: ");

            if (!scanner.hasNextLine()) {
                System.out.println();
                System.out.println("Input closed. Goodbye.");
                return;
            }
            String input = scanner.nextLine().trim();
            switch (input) {
                case "1":
                    forEachProvider(client -> printUpcomingLaunches(client, 3));
                    break;
                case "2":
                    launchService.checkForUpdatesAcrossProviders();
                    break;
                case "3":
                    System.out.println("Goodbye.");
                    return;
                default:
                    System.out.println("Invalid option. Please try again.");
                    break;
            }
        }
    }

    /**
     * Fetches and prints the next launches of one provider; errors are printed, not thrown.
     *
     * @param client provider client.
     * @param count number of launches to show.
     */
    private void printUpcomingLaunches(UpcomingLaunchClient client, int count) {
        System.out.printf("%s - Next %d Upcoming Launches%n", client.getProviderName(), count);
        try {
            List<Launch> launches = client.fetchUpcomingLaunches(count);
            if (launches.isEmpty()) {
                System.out.println("No upcoming launches found.");
                return;
            }
            for (int i = 0; i < launches.size(); i++) {
                System.out.printf(
                    "Launch %d%n%s%n",
                    i + 1,
                    LaunchDetailsFormatter.formatLaunchDetails(client.getProviderName(), launches.get(i))
                );
                if (i < launches.size() - 1) {
                    System.out.println();
                }
            }
        } catch (RateLimitException e) {
            System.out.printf(
                "Skipping %s: API throttled. Retry in %d seconds.%n",
                client.getProviderName(),
                e.getRetryAfterSeconds()
            );
        } catch (Exception e) {
            System.out.println("Error fetching upcoming launches: " + e.getMessage());
        }
    }

    /**
     * Runs an action for every provider, separated by a blank line.
     *
     * @param action action to run per provider.
     */
    private void forEachProvider(ProviderAction action) {
        for (int i = 0; i < providers.size(); i++) {
            action.run(providers.get(i));
            if (i < providers.size() - 1) {
                System.out.println();
            }
        }
    }

    @FunctionalInterface
    private interface ProviderAction {
        /**
         * Performs the action for one provider.
         *
         * @param client provider client.
         */
        void run(UpcomingLaunchClient client);
    }
}
