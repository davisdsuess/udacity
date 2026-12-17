package com.cosmochain;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.cosmochain.support.ConsoleNotifier;
import com.cosmochain.support.Launch;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Unit tests for console output: the CLI menu loop (without network options) and the
 * {@link ConsoleNotifier} message layout.
 */
@DisplayName("Console: CLI menu and notifier output")
class CliAndConsoleNotifierTest {
    private final ByteArrayOutputStream captured = new ByteArrayOutputStream();
    private PrintStream originalOut;
    private InputStream originalIn;

    /**
     * Redirects standard output so it can be asserted.
     */
    @BeforeEach
    void captureStdout() {
        originalOut = System.out;
        originalIn = System.in;
        System.setOut(new PrintStream(captured, true, StandardCharsets.UTF_8));
    }

    /**
     * Restores the original standard streams.
     */
    @AfterEach
    void restoreStreams() {
        System.setOut(originalOut);
        System.setIn(originalIn);
    }

    /**
     * Verifies the notifier prints provider, change type and the formatted launch.
     */
    @Test
    @DisplayName("ConsoleNotifier prints [provider] CHANGE_TYPE followed by the launch details")
    void consoleNotifierPrintsProviderChangeTypeAndDetails() {
        Launch launch = new Launch("x-1", "Falcon 9 Block 5 | EchoStar 25", "2026-03-10T03:14:00Z", null, null);

        new ConsoleNotifier().notify("SpaceX", "NEW", launch);

        String out = output();
        assertAll(
            () -> assertTrue(out.contains("[SpaceX] NEW"), out),
            () -> assertTrue(out.contains("Mission: Falcon 9 Block 5 | EchoStar 25"), out),
            () -> assertTrue(out.contains("Date: 2026-03-10"), out),
            () -> assertTrue(out.contains("Time: 03:14:00"), out),
            () -> assertTrue(out.contains("Time Zone: UTC"), out)
        );
    }

    /**
     * Verifies the menu rejects unknown input and exits on option 3.
     */
    @Test
    @DisplayName("CLI shows the menu, rejects an unknown option and exits on 3")
    void menuRejectsUnknownOptionAndExits() {
        feedStdin("9\n3\n");

        App.main(new String[0]);

        String out = output();
        assertAll(
            () -> assertTrue(out.contains("CosmoChain Notification Service"), out),
            () -> assertTrue(out.contains("1) View next 3 upcoming launches (ALL providers)"), out),
            () -> assertTrue(out.contains("2) Check for updates (ALL providers)"), out),
            () -> assertTrue(out.contains("Invalid option. Please try again."), out),
            () -> assertTrue(out.contains("Goodbye."), out)
        );
    }

    /**
     * Verifies the menu ends cleanly when standard input is closed instead of crashing.
     */
    @Test
    @DisplayName("CLI ends cleanly when input is closed (no NoSuchElementException)")
    void menuEndsWhenInputIsClosed() {
        feedStdin("");

        App.main(new String[0]);

        String out = output();
        assertTrue(out.contains("Input closed. Goodbye."), out);
    }

    /**
     * Replaces standard input with the given text.
     *
     * @param text simulated keyboard input.
     */
    private static void feedStdin(String text) {
        System.setIn(new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8)));
    }

    /**
     * Returns everything printed to standard output so far.
     *
     * @return captured output.
     */
    private String output() {
        return captured.toString(StandardCharsets.UTF_8);
    }
}
