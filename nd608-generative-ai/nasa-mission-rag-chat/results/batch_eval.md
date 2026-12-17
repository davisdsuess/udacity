# Batch evaluation results

- Run: 2026-12-10T13:22:32+00:00
- Collection: `./chroma_db_openai` / `nasa_space_missions_text`
- Answer model: `gpt-4.1-mini`, top-k: 5, mission filter: on
- Questions: 9

## Aggregate per metric

| Metric | Mean | Min | Max | n |
|---|---|---|---|---|
| bleu | 0.108 | 0.000 | 0.495 | 9 |
| context_precision | 0.691 | 0.000 | 1.000 | 9 |
| faithfulness | 0.871 | 0.700 | 1.000 | 9 |
| response_relevancy | 0.582 | 0.000 | 1.000 | 9 |
| rouge_l | 0.269 | 0.139 | 0.641 | 9 |

## Per question

| ID | Category | Mission | bleu | context_precision | faithfulness | response_relevancy | rouge_l | Note |
|---|---|---|---|---|---|---|---|---|
| q01 | overview | apollo_11 | 0.495 | 1.000 | 1.000 | 0.907 | 0.524 |  |
| q02 | crew | apollo_11 | 0.093 | 1.000 | 1.000 | 0.932 | 0.641 |  |
| q03 | timeline | apollo_11 | 0.057 | 1.000 | 0.700 | 0.000 | 0.163 |  |
| q04 | technical | apollo_11 | 0.074 | 1.000 | 1.000 | 0.829 | 0.173 |  |
| q05 | emergency | apollo_13 | 0.043 | 0.000 | 0.750 | 0.000 | 0.165 |  |
| q06 | emergency | apollo_13 | 0.077 | 0.833 | 0.917 | 0.863 | 0.165 |  |
| q07 | crew | apollo_13 | 0.000 | 0.806 | 0.889 | 0.000 | 0.158 |  |
| q08 | disaster analysis | challenger | 0.028 | 0.583 | 0.750 | 0.708 | 0.139 |  |
| q09 | crew | challenger | 0.104 | 0.000 | 0.833 | 1.000 | 0.289 |  |

## Answers

### q01 (overview): What was the purpose of the Apollo 11 mission?

**Expected:** The purpose of Apollo 11 was to land men on the lunar surface and to return them safely to Earth. The landing met the national commitment made on May 25, 1961 to land men on the Moon before the end of the decade.

**Answer:** The purpose of the Apollo 11 mission was to land men on the lunar surface and return them safely to Earth [Source 1, Source 4]. This mission accomplished the basic objective of the Apollo Program by landing two men on the Moon, deploying experiment packages, collecting lunar material samples, and taking surface photographs before returning safely to Earth [Source 2].

**Retrieved sources:** apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#19, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#38, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#34, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#20, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#1167

### q02 (crew): Who were the members of the Apollo 11 crew and what were their roles?

**Expected:** Neil A. Armstrong was the Commander, Michael Collins the Command Module Pilot, and Edwin E. "Buzz" Aldrin, Jr. the Lunar Module Pilot.

**Answer:** The members of the Apollo 11 crew were Neil A. Armstrong, Commander; Michael Collins, Command Module Pilot; and Edwin E. Aldrin, Jr., Lunar Module Pilot [Source 1][Source 2][Source 3].

**Retrieved sources:** apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#20, apollo_11/19900066485_textract_full_text#1005, apollo_11/a11transscript_cm_textract_full_text#5, apollo_11/19900066485_textract_full_text#1004, apollo_11/a11transcript_pao_textract_full_text#3023

### q03 (timeline): When did the Apollo 11 lunar module land on the Moon, and where?

**Expected:** The lunar module landed in the Sea of Tranquility at 102:45:40 ground elapsed time on July 20, 1969, about 1100 feet downrange of the planned landing point; Armstrong then reported "Houston, Tranquility Base here. The Eagle has landed."

**Answer:** The retrieved documents do not specify the exact date, time, or location of the Apollo 11 lunar module landing on the Moon. They do state that the mission's primary objective was to land men on the lunar surface and return them safely to Earth, which was accomplished by landing two men on the Moon and deploying experiments, collecting samples, and taking photographs [Source 1, Source 3, Source 4]. However, the precise landing time and site are not given in the provided context.

**Retrieved sources:** apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#20, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#1167, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#34, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#38, apollo_11/a11transcript_pao_textract_full_text#1386

### q04 (technical): What computer alarm did the Apollo 11 crew report during the powered descent, and how did Mission Control respond?

**Expected:** During the descent the crew reported a 1202 program alarm and asked for a reading on it; Mission Control (CAPCOM) answered that they were GO on that alarm, so the descent continued.

**Answer:** During the Apollo 11 powered descent, the crew reported a series of five computer program alarms indicating a computer overload condition. The first alarm occurred approximately 5 minutes after ignition, around 5 minutes 16 seconds into the descent. These alarms continued intermittently for more than 4 minutes. Although the alarms suggested possible computer overloading and could cause violations of mission rules such as velocity differences, they did not degrade any primary guidance or control functions. The alarms also interfered somewhat with early assessment of the landing approach by the crew.

Mission Control had decided before flight that such bailout-type alarms would not prevent continuation of the descent. Since the alarms did not occur continually and proper computer navigation functions were still being performed, the decision was made to continue the descent despite the alarms. The alarms occasionally precluded monitoring of the computer information display but did not compromise the trajectory or engine performance, which remained nominal [Source 1, Source 2, Source 4, Source 5].

**Retrieved sources:** apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#276, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#1137, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#275, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#1138, apollo_11/NASA_NTRS_Archive_19710015566_textract_full_text#137

### q05 (emergency): What problem did the Apollo 13 crew report around 55 hours 55 minutes into the mission?

**Expected:** The crew reported "Houston, we've had a problem" with a Main B bus undervolt alarm and a large bang. The pressure in the service module liquid oxygen tank number 2 dropped rapidly and fuel cells 1 and 3 failed shortly afterwards.

**Answer:** The retrieved documents do not say what problem the Apollo 13 crew reported around 55 hours 55 minutes into the mission. The closest relevant information is that at 53 hours 55 minutes, the waste water dump and fuel cell purge were complete, but no problem is mentioned at or near 55:55 GET [Source 2].

**Retrieved sources:** apollo_13/AS13_PAO_textract_full_text#374, apollo_13/AS13_PAO_textract_full_text#835, apollo_13/AS13_PAO_textract_full_text#1263, apollo_13/AS13_PAO_textract_full_text#801, apollo_13/AS13_PAO_textract_full_text#348

### q06 (emergency): How did the Apollo 13 crew and Mission Control decide to bring the crew home after the oxygen tank failure?

**Expected:** The lunar landing was scrubbed and the mission became a lunar fly-by (deep space abort). Because of the increased load on fuel cell 2 and the dropping pressure in the remaining oxygen tank, the lunar module was used as a lifeboat, using its consumables for life support, and a descent propulsion system burn at about 61 hours 30 minutes put the spacecraft back on a free return trajectory.

**Answer:** After the oxygen tank failure on Apollo 13, the crew and Mission Control decided to use the Lunar Module as a lifeboat to bring the crew safely back to Earth. This decision was based on the Lunar Module's available consumables, including oxygen and electrical power, which could support the crew during the return trip. Mission Control instructed the crew to activate procedures related to the Lunar Module, such as going to Activation 12, Step 3 to get the batteries in high taps, indicating preparations to rely on the Lunar Module systems for survival and return. This approach was necessary because the command module was losing oxygen flow, particularly through fuel cell three, and isolating the search tank was intended to preserve oxygen for entry if needed. The crew could also open a tunnel to use oxygen from the Lunar Module if necessary [Source 1], [Source 2], [Source 3].

**Retrieved sources:** apollo_13/AS13_PAO_textract_full_text#955, apollo_13/AS13_PAO_textract_full_text#956, apollo_13/AS13_PAO_textract_full_text#1002, apollo_13/AS13_PAO_textract_full_text#3747, apollo_13/AS13_PAO_textract_full_text#3358

### q07 (crew): Who flew on Apollo 13?

**Expected:** Commander Jim Lovell, Command Module Pilot Jack Swigert and Lunar Module Pilot Fred Haise.

**Answer:** The retrieved documents do not provide a full crew list for Apollo 13. However, they mention the following astronauts associated with the mission:

- Jack Swigert (reported Fred Haise is inside the lunar module) [Source 4]
- Fred Haise (inside the lunar module) [Source 4]
- John Young (backup Commander for this mission) [Source 4]

No other crew members are named in the provided context.

**Retrieved sources:** apollo_13/AS13_PAO_textract_full_text#3344, apollo_13/AS13_PAO_textract_full_text#3710, apollo_13/AS13_PAO_textract_full_text#955, apollo_13/AS13_PAO_textract_full_text#841, apollo_13/AS13_PAO_textract_full_text#696

### q08 (disaster analysis): What did the public affairs commentary report in the moments after the Challenger throttled up during ascent?

**Expected:** About 1 minute 15 seconds after launch, shortly after "Challenger, go with throttle up", the commentator said flight controllers were looking very carefully at the situation, then "Obviously a major malfunction", "We have no downlink", and reported that the flight dynamics officer said the vehicle had exploded; contingency procedures were put into effect and recovery forces were checked.

**Answer:** The public affairs commentary reported that the ascent phase of Challenger appeared normal through approximately the completion of the roll program and the throttle down, followed by the engine throttle back to 104% shortly after lift-off at 11:38 a.m. Eastern time. This indicated that the shuttle's initial ascent and throttle-up sequence were proceeding nominally before the incident occurred about one minute after ascent [Source 2], [Source 3].

**Retrieved sources:** challenger/108-AAG_STS-51L_Mission_Audio_transcript#368, challenger/108-AAG_STS-51L_Mission_Audio_transcript#343, challenger/108-AAG_STS-51L_Mission_Audio_transcript#354, challenger/108-AAG_STS-51L_Mission_Audio_transcript#374, challenger/108-AAG_STS-51L_Mission_Audio_transcript#49

### q09 (crew): Who were the crew members of the Challenger STS-51L mission?

**Expected:** Commander Francis "Dick" Scobee, pilot Michael Smith, mission specialists Judith Resnik, Ellison Onizuka and Ronald McNair, payload specialist Greg Jarvis, and teacher-in-space participant Christa McAuliffe.

**Answer:** The crew members of the Challenger STS-51L mission were:

- Commander Francis "Dick" Scobie
- Pilot Michael J. Smith
- Judy Resnick
- Ronald McNair
- Ellison Onizuka
- Gregory Jarvis
- Christa McAuliffe

This is confirmed in the mission audio transcripts honoring the crew and reporting on the accident aftermath [Source 1], [Source 2].

**Retrieved sources:** challenger/109-AAG_STS-51L_Mission_Audio_transcript#277, challenger/108-AAG_STS-51L_Mission_Audio_transcript#368, challenger/107-AAG_STS-51L_Mission_Audio_transcript#41, challenger/109-AAG_STS-51L_Mission_Audio_transcript#276, challenger/107-AAG_STS-51L_Mission_Audio_transcript#123
