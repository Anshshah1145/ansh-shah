
# Engineering Decisions

**Author:** Ansh Tarang Shah
**Assignment:** AI Research Engineer Intern – Aeron Systems

## 1. The Technician Visit

**First choice:** S03

**Second choice:** S02

### Reason for selecting S03

I selected S03 because its temperature sensor recorded
the same value of 6.5°C for 481 consecutive readings.
It also recorded four sudden temperature errors.
Temperature is an important and commonly used
measurement in climate analysis. Incorrect temperature
readings can affect the accuracy of the climate report.

### First action during the visit

I would first test the temperature sensor by comparing
its readings with a reliable thermometer. If no sensor
fault is found, I would check for possible human errors,
incorrect installation or changes in settings. I would
also review the maintenance history and investigate
when the sudden temperature changes started.


### Why not S02?

S02 is my second choice because we already have a
possible explanation for its pressure error. The
pressure readings changed after the pressure board
was replaced without calibration. However, the exact
cause of S03's temperature errors is still unclear
and may require more investigation. Therefore, I
would prioritize S03, provided the problem is
still occurring.

## 2. My Least Certain Decision

**Station:** S04

**Issue:** Possible rain gauge blockage

**Decision:** Exclude

### Evidence supporting my decision

I am least certain about S04 because unusual rainfall
readings were recorded on the same day the rain gauge
was cleaned. It is possible that trapped water was
released during cleaning, causing incorrect readings.

### Evidence against my decision

However, we cannot be completely sure that the rain
gauge caused the problem. The readings could represent
actual rainfall at that location. There is not enough
evidence to confirm the exact cause.

### Additional information required

I would check historical weather radar records for
that location and time to confirm whether actual
rainfall occurred before making a final decision.

## 3. Where AI Was Wrong

### What was wrong

I overestimated the time required to complete
the task and suggested a more complicated approach
than necessary. Some tasks could be completed using
simpler methods without adding unnecessary features.
### How I identified the mistake

While implementing the solution, I realised that
focusing on the actual assignment requirements
allowed me to complete tasks in less time.

This experience taught me that AI suggestions
should not be followed blindly. Human judgement
is necessary to select the right approach, verify
accuracy and avoid unnecessary complexity.


## 4. Scaling to 500 Weather Stations

### What I would change

I would use cloud-based storage because it is highly
scalable and allows us to increase resources according
to our requirements. Managed cloud services would
reduce server maintenance, while pay-as-you-go pricing
would help manage costs based on actual usage.


### What I would remove

I would remove the manual review of every graph and
CSV file because reviewing data from 500 stations
would be difficult and time-consuming.

Instead, I would use automated quality checks and
a central dashboard to highlight suspicious readings
that require further investigation.

### What I would refuse to automate

I would not fully automate the final approval of
uncertain data corrections or exclusions. Although
automation can identify potential errors, it may not
always distinguish genuine weather conditions from
sensor faults.

Therefore, a final manual inspection and approval
would be necessary before making critical decisions.
This would help maintain data accuracy and reliability.


## 5. Solar Noon Calculation by Hand

**Station:** S04

**Date:** 20 March 2025

The longitude of station S04 is approximately 105.146° West.

- Earth rotates 360° in 24 hours.
- 1° of longitude represents 4 minutes.
- Time difference = 105.146 × 4 = 420.58 minutes.
- Solar noon = 12:00 + 7 hours and 35 seconds.
- Equation of time correction = approximately +7.5 minutes.

Therefore, the Sun was highest at approximately 19:08 UTC
on 20 March 2025.

### Usefulness

This helps us check whether the solar radiation (GHI) readings
match the expected position of the Sun. It is useful for
identifying incorrect timestamps, clock shifts and possible
sensor errors.