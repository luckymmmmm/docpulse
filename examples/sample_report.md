# Systems Analysis of a University Library Booking Service

## Introduction
A university library offers study rooms that students book through an online service. This report applies systems analysis to the booking service, its users and its constraints [1]. The goal is to find where requests are delayed and which parts of the system cause double bookings.

## Current System
The service has a web form, a shared calendar and a librarian who confirms each request. Students submit a booking, the librarian checks the calendar, and a confirmation is sent by email. Figure 1 shows this flow. The manual check is the slowest step, and two librarians can confirm the same room at once (Brown, 2021). Peak demand occurs during examination weeks, when the queue of unconfirmed requests grows and students arrive without a reserved room.

## Requirements
The service must confirm a booking immediately, prevent overlapping reservations, and release rooms that nobody occupies within fifteen minutes. Librarians need a daily overview. Table 1 lists the priorities agreed with library staff and student representatives.

## Proposed Design
The proposed system replaces manual confirmation with a transaction that reserves a room only if the time slot is free [2]. A scheduled job releases unused rooms. Librarians handle exceptions instead of every request.

## Conclusion
Automating confirmation removes the main bottleneck of the booking service and prevents double bookings.

## References
1. Brown A. Systems thinking for services. 2021.
2. Lee K. Designing reservation software. 2022.
