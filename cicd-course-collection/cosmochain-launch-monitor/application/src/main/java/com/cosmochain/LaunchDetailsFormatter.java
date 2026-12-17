package com.cosmochain;

import com.cosmochain.support.Launch;
import java.time.OffsetDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Turns a {@link Launch} into the multi-line text shown in the CLI and in notifications.
 *
 * <p>SpaceX and NASA have their own layouts; any other provider gets a generic two-line layout.
 * Missing or blank values are always printed as {@code N/A}, never as {@code null} or empty text.
 */
public final class LaunchDetailsFormatter {
    private static final String NOT_AVAILABLE = "N/A";
    private static final DateTimeFormatter TIME_OUTPUT_FORMAT = DateTimeFormatter.ofPattern("HH:mm:ss");
    private static final Pattern TRAILING_OFFSET = Pattern.compile("([+-]\\d{2}:\\d{2})$");

    /**
     * Utility class constructor.
     */
    private LaunchDetailsFormatter() {
    }

    /**
     * Formats launch details with the provider-specific layout.
     *
     * @param provider provider label that selects the layout ("SpaceX", "NASA" or anything else).
     * @param launch launch to format.
     * @return formatted, multi-line launch details.
     */
    public static String formatLaunchDetails(String provider, Launch launch) {
        if ("SpaceX".equals(provider)) {
            DateTimeParts dateTime = splitUtcDateTime(launch.dateUtc);
            return String.format(
                "Mission: %s%nFlight Number: %s%nDate: %s%nTime: %s%nTime Zone: %s%nDetails: %s",
                launch.name,
                orNotAvailable(launch.flightNumber),
                dateTime.date,
                dateTime.time,
                dateTime.timezone,
                orNotAvailable(launch.details)
            );
        }

        if ("NASA".equals(provider)) {
            DateTimeParts dateTime = splitUtcDateTime(launch.dateUtc);
            return String.format(
                "Mission: %s%nDate: %s%nTime: %s%nTime Zone: %s%nDetails: %s",
                launch.name,
                dateTime.date,
                dateTime.time,
                dateTime.timezone,
                orNotAvailable(launch.details)
            );
        }

        return String.format("Name: %s%nDate/Time: %s", launch.name, launch.dateUtc);
    }

    /**
     * Returns the value, or {@code N/A} when it is null or only whitespace.
     *
     * @param value raw field value.
     * @return display value.
     */
    private static String orNotAvailable(String value) {
        return value == null || value.isBlank() ? NOT_AVAILABLE : value;
    }

    /**
     * Splits a provider date-time into date, time and timezone label.
     *
     * <p>ISO-8601 values with an offset are parsed exactly. Anything else goes through a lenient
     * fallback that cuts the text at the {@code T} separator.
     *
     * @param dateUtc raw provider date-time text.
     * @return date, time and timezone parts ({@code N/A} where unknown).
     */
    private static DateTimeParts splitUtcDateTime(String dateUtc) {
        if (dateUtc == null || dateUtc.isBlank()) {
            return new DateTimeParts(NOT_AVAILABLE, NOT_AVAILABLE, NOT_AVAILABLE);
        }

        try {
            OffsetDateTime parsed = OffsetDateTime.parse(dateUtc);
            return new DateTimeParts(
                parsed.toLocalDate().toString(),
                parsed.toLocalTime().format(TIME_OUTPUT_FORMAT),
                formatTimezone(parsed.getOffset().getId())
            );
        } catch (DateTimeParseException ignored) {
            // Not strict ISO-8601 with an offset: use the lenient fallback below.
        }

        String timezone = extractTimezone(dateUtc);
        // Drop the zone designator so it does not end up inside the time part.
        String normalized = TRAILING_OFFSET.matcher(dateUtc.replace("Z", "")).replaceFirst("");
        int tIndex = normalized.indexOf('T');
        if (tIndex > 0 && tIndex < normalized.length() - 1) {
            String datePart = normalized.substring(0, tIndex);
            String timePart = normalized.substring(tIndex + 1);
            if (timePart.length() > 8) {
                timePart = timePart.substring(0, 8);
            }
            return new DateTimeParts(datePart, timePart, timezone);
        }

        return new DateTimeParts(normalized, NOT_AVAILABLE, timezone);
    }

    /**
     * Extracts the timezone label from a raw (non-ISO) date-time string.
     *
     * @param rawDateTime raw date-time value.
     * @return {@code UTC}, {@code UTC±hh:mm} or {@code N/A} when no zone is present.
     */
    private static String extractTimezone(String rawDateTime) {
        if (rawDateTime.endsWith("Z")) {
            return "UTC";
        }

        Matcher tzMatch = TRAILING_OFFSET.matcher(rawDateTime);
        if (tzMatch.find()) {
            return formatTimezone(tzMatch.group(1));
        }
        return NOT_AVAILABLE;
    }

    /**
     * Converts an offset id into the label used in the CLI.
     *
     * @param offset offset id such as {@code Z}, {@code +00:00} or {@code +02:30}.
     * @return {@code UTC} for a zero offset, otherwise {@code UTC} followed by the offset.
     */
    private static String formatTimezone(String offset) {
        if ("Z".equals(offset) || "+00:00".equals(offset) || "-00:00".equals(offset)) {
            return "UTC";
        }
        if (offset.startsWith("+") || offset.startsWith("-")) {
            return "UTC" + offset;
        }
        return offset;
    }

    private static class DateTimeParts {
        private final String date;
        private final String time;
        private final String timezone;

        /**
         * Holds formatted date/time fields used by provider output templates.
         *
         * @param date output date value.
         * @param time output time value.
         * @param timezone output timezone value.
         */
        private DateTimeParts(String date, String time, String timezone) {
            this.date = date;
            this.time = time;
            this.timezone = timezone;
        }
    }
}
