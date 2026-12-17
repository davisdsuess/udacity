package com.cosmochain;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.cosmochain.support.Launch;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Unit tests for {@link LaunchDetailsFormatter}: provider layouts, date/time splitting,
 * timezone labels and defaults for missing or blank fields.
 */
@DisplayName("LaunchDetailsFormatter: CLI output layout")
class LaunchDetailsFormatterTest {
    /**
     * Verifies SpaceX formatting for UTC timestamps and blank details.
     */
    @Test
    @DisplayName("SpaceX: Zulu timestamp is split into date/time/UTC and blank details become N/A")
    void formatsSpaceXLaunchWithIsoZuluAndBlankDetailsSafely() {
        Launch launch = new Launch("id-1", "Starlink", "2026-07-01T10:20:30Z", "52", "   ");

        String output = LaunchDetailsFormatter.formatLaunchDetails("SpaceX", launch);

        assertAll(
            () -> assertTrue(output.contains("Mission: Starlink"), output),
            () -> assertTrue(output.contains("Flight Number: 52"), output),
            () -> assertTrue(output.contains("Date: 2026-07-01"), output),
            () -> assertTrue(output.contains("Time: 10:20:30"), output),
            () -> assertTrue(output.contains("Time Zone: UTC"), output),
            () -> assertTrue(output.contains("Details: N/A"), output)
        );
    }

    /**
     * Verifies NASA formatting for explicit timezone offsets.
     */
    @Test
    @DisplayName("NASA: non-UTC offset is labelled UTC+hh:mm and no flight number line is shown")
    void formatsNasaLaunchWithOffsetTimezone() {
        Launch launch = new Launch("id-2", "Artemis", "2026-08-01T13:14:15+02:30", null, "Moon mission");

        String output = LaunchDetailsFormatter.formatLaunchDetails("NASA", launch);

        assertAll(
            () -> assertTrue(output.contains("Mission: Artemis"), output),
            () -> assertTrue(output.contains("Date: 2026-08-01"), output),
            () -> assertTrue(output.contains("Time: 13:14:15"), output),
            () -> assertTrue(output.contains("Time Zone: UTC+02:30"), output),
            () -> assertTrue(output.contains("Details: Moon mission"), output),
            () -> assertFalse(output.contains("Flight Number"), output)
        );
    }

    /**
     * Verifies generic fallback formatting for unknown providers.
     */
    @Test
    @DisplayName("Unknown provider uses the generic Name / Date-Time layout")
    void formatsUnknownProviderUsingFallbackLayout() {
        Launch launch = new Launch("id-3", "Generic Mission", "raw-date", null, null);

        String output = LaunchDetailsFormatter.formatLaunchDetails("Other", launch);

        assertEquals(String.format("Name: Generic Mission%nDate/Time: raw-date"), output);
    }

    /**
     * Verifies missing values fall back to N/A instead of printing "null".
     */
    @Test
    @DisplayName("SpaceX: missing flight number, details and date are shown as N/A, never as null")
    void missingSpaceXFieldsDefaultToNotAvailable() {
        Launch launch = new Launch("id-4", "Transporter", null, null, null);

        String output = LaunchDetailsFormatter.formatLaunchDetails("SpaceX", launch);

        assertAll(
            () -> assertTrue(output.contains("Flight Number: N/A"), output),
            () -> assertTrue(output.contains("Date: N/A"), output),
            () -> assertTrue(output.contains("Time: N/A"), output),
            () -> assertTrue(output.contains("Time Zone: N/A"), output),
            () -> assertTrue(output.contains("Details: N/A"), output),
            () -> assertFalse(output.contains("null"), output)
        );
    }

    /**
     * Verifies a blank flight number is treated like a missing one.
     */
    @Test
    @DisplayName("SpaceX: blank flight number is shown as N/A")
    void blankFlightNumberDefaultsToNotAvailable() {
        Launch launch = new Launch("id-5", "Crew-12", "2026-02-01T00:00:00Z", " ", "Crew rotation");

        String output = LaunchDetailsFormatter.formatLaunchDetails("SpaceX", launch);

        assertTrue(output.contains("Flight Number: N/A"), output);
    }

    /**
     * Verifies a blank NASA details field is replaced by N/A.
     */
    @Test
    @DisplayName("NASA: blank details become N/A")
    void blankNasaDetailsDefaultToNotAvailable() {
        Launch launch = new Launch("id-6", "Artemis III", "2026-08-01T13:14:15Z", null, "\t ");

        String output = LaunchDetailsFormatter.formatLaunchDetails("NASA", launch);

        assertTrue(output.contains("Details: N/A"), output);
    }

    /**
     * Verifies negative offsets and explicit +00:00 offsets are labelled consistently.
     */
    @Test
    @DisplayName("Offsets: -05:00 becomes UTC-05:00 and +00:00 becomes UTC")
    void formatsNegativeAndZeroOffsets() {
        String negative = LaunchDetailsFormatter.formatLaunchDetails(
            "NASA", new Launch("id-7", "Negative", "2026-01-01T08:00:00-05:00", null, "x"));
        String zero = LaunchDetailsFormatter.formatLaunchDetails(
            "NASA", new Launch("id-8", "Zero", "2026-01-01T08:00:00+00:00", null, "x"));

        assertAll(
            () -> assertTrue(negative.contains("Time Zone: UTC-05:00"), negative),
            () -> assertTrue(zero.contains("Time Zone: UTC"), zero),
            () -> assertFalse(zero.contains("UTC+00:00"), zero)
        );
    }

    /**
     * Verifies the non-ISO fallback parser for timestamps without an offset.
     */
    @Test
    @DisplayName("Fallback: timestamp without offset keeps date/time and reports timezone N/A")
    void formatsTimestampWithoutOffsetUsingFallbackParser() {
        Launch launch = new Launch("id-9", "Local", "2026-03-04T05:06:07.123", "1", "x");

        String output = LaunchDetailsFormatter.formatLaunchDetails("SpaceX", launch);

        assertAll(
            () -> assertTrue(output.contains("Date: 2026-03-04"), output),
            () -> assertTrue(output.contains("Time: 05:06:07"), output),
            () -> assertTrue(output.contains("Time Zone: N/A"), output)
        );
    }

    /**
     * Verifies the fallback parser for a non-ISO value that still ends with an offset.
     */
    @Test
    @DisplayName("Fallback: non-ISO value with trailing offset still gets a UTC+hh:mm label")
    void formatsNonIsoTimestampWithTrailingOffset() {
        Launch launch = new Launch("id-10", "Odd", "2026-03-04T5:06+03:00", null, "x");

        String output = LaunchDetailsFormatter.formatLaunchDetails("NASA", launch);

        assertAll(
            () -> assertTrue(output.contains("Date: 2026-03-04"), output),
            () -> assertTrue(output.contains("Time: 5:06" + System.lineSeparator()), output),
            () -> assertTrue(output.contains("Time Zone: UTC+03:00"), output)
        );
    }

    /**
     * Verifies a date-only value is shown as the date with time N/A.
     */
    @Test
    @DisplayName("Fallback: date-only value shows time N/A")
    void formatsDateOnlyValue() {
        Launch launch = new Launch("id-11", "DateOnly", "2026-12-24", null, "x");

        String output = LaunchDetailsFormatter.formatLaunchDetails("NASA", launch);

        assertAll(
            () -> assertTrue(output.contains("Date: 2026-12-24"), output),
            () -> assertTrue(output.contains("Time: N/A"), output),
            () -> assertTrue(output.contains("Time Zone: N/A"), output)
        );
    }
}
