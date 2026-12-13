# Likely jury questions, in English

20–30 second answers. Short sentence first; numbers only if they push. Every number is checked in the repo (source in brackets). Full detail in Spanish: `pitch/preguntas.md`. Agree first where they're right.

## The business ones (new: fairs pay)

### B1. «Your demo is a networking night. Your customer is a fair. Where's the stand report?»

Fair point. Today the product counts the room: who crossed paths with whom, which conversations worth having happened, and a heat map of where people talked. A stand report is the same data cut by zone: who stopped at your stand, for how long, and whether they were the profile you wanted. It's not built yet. That's the first thing we build for a fair.

### B2. «Why would a fair pay 150 € per stand?»

Because stands are their money and they lose a quarter to a third of exhibitors every year. 60% of a trade fair's revenue comes from stands (CEIR, 2026), and 25–35% of exhibitors leave each year (Map Your Show). At Forempleo UC3M, 158 stands at 3,000 € each: keeping five more companies is 15,000 € a year (our assumption). Our price is 150 € per stand, 5% on top of the stand price. Exhibitors already pay 255–685 $ per fair just to scan badges (Vendelux, 2026). The price is our proposal, not validated.

### B3. «Why not per attendee?»

At a fair with 7,000 visitors a day, 3 € per attendee is 21,000 € a day, more than what we save the organiser. The value is in the stands, so the price goes on the stands. For a small community event with no stands, per attendee still works.

### B4. «So what's Nova in this?»

The pilot partner. Nova runs repeat events in 30+ cities with people who said yes, which is exactly where we test it. And the «who you missed» list is the input their matching (Gravity, Curated Matching) is missing. But the customer who pays is the fair.

### B5. «Have you talked to any organiser?»

If you got one today, say who and what they said. If not: «Not yet. Our first step is a real Nova event and two university job fairs.» Don't make one up.

## The five hard ones

### D1. «Your star case is a false negative. Ignacio and Andrés spent 305 seconds in the same group and the detector missed it.»

Both facts are true. In the simulation's truth they spent 5 minutes in a group of five right at the start, and the detector doesn't count it. That's why the phone says «you crossed paths», never «you talked».
- «Who you missed» doesn't come from the camera. Claude decides who's worth meeting before the event, from what each person wrote. The camera only removes people you already met.
- The two errors cost differently. A missed encounter (68 of 278 pairs) gives you a name you already know: you decide. An invented one removes a candidate.
- What's weak: of the 397 pairs the camera reports, 210 are real (53%). We don't sell that list.

(`app/simulador/salida/caso_R066_R051.md`, `comparacion.json`)

### D2. «What happened live just now? The night is simulated, the texts are from Saturday.»

The L key. Claude got the room at that instant (who's there, where, with whom, for how long) and the 48 profiles, and decided whether to alert Andrés, about whom, and who makes the intro. Measured on 13 Dec: 5.3 s, 0.23 $ cold cache; across the recorded night, 31 calls, median 7.4 s, 0.03 $ each. Not live, and we say so: the night (simulated), the two Claude lists (computed Saturday) and Nova (saved).

(`app/aviso/NOTAS.md`)

### D3. «The camera doesn't read cards. Has any real person's data gone through Claude?»

No. Claude has only seen Nova's dataset (anonymised trajectories, invented names and companies) and the simulated night. And yes, the camera doesn't read the cards yet.
- What works with the real camera (Imou, 2.62 m up): one dot per person in metres, through the same server. 20–30 cm error standing still. Under 0.1 s from frame to dot.
- The cards decode in simulation up to 8 m; not tested printed yet.
- Without a card, a dot has no name and never reaches Claude. On purpose.

### D4. «91% for "you didn't meet" compared to what? Saying "no" to everything gives 75%. And your 22 of 65 is really 17.»

Compared to that 75%, and you're right on both. When the camera says «you didn't meet», it's right 663 of 731 times (91%); always saying no is right 850 of 1,128 (75%). And yes, 17 really happened, not 22. The camera over-counts, so the real problem is bigger than the screen shows. Group detection F1 is 0.62; on ConfLab, the best public real-event dataset, classic methods get 0.51. Not measured in a real room yet.

### D5. «Your two Claudes disagree: 60 of the 103 recommendations were marked "not worth it" before the event.»

They answer different questions. Before: is this conversation worth having (high bar, 65 of 984 pairs). After: among who you didn't meet, what's your best remaining option. The agreement that matters: of the 43 worth-having conversations that didn't happen, 40 are in someone's «who you missed».

## Short ones

- **«How do you know they talked?»** We don't, and we don't say it. «Crossed paths», not «talked». What's solid is the opposite: if you were never in the same group, you didn't talk.
- **«Is it legal?»** Designed for it, in our reading (not legal advice). No faces, no audio, no stored video, no recognising anyone by appearance: not biometrics. Only people who show their card have a name. Organisers only get numbers of 5+. GSMA was fined 200,000 € for facial recognition at MWC 2021; that's what we don't do.
- **«Why Claude and not rules?»** What people want is free text: «family doctors who refer patients». Rules on the checkboxes gave 135 worth-having conversations; Claude, 65. It dropped 97 rule matches (Ignacio paired with a foundation's comms person) and found 27 the rules missed. Asked twice, 1,959 of 1,968 verdicts match.
- **«Why don't Swapcard or Cvent do this?»** Apps only know what people declare, and more than half their requests get ignored. Nothing stops them copying it; our edge is the room data, not the app.
- **«200 people, one camera?»** One camera covers a zone, not a hall. Several cameras, same floor plan in metres; the server already merges them. Next thing to test at a real event.
- **«Where does the 60% / 25–35% come from?»** CEIR 2026 (revenue split) and Map Your Show 2025 (exhibitor churn). Sources in `pitch/pizarra.md`.

## If you don't know

«We haven't measured that yet.» Better than a made-up number.
