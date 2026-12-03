Logic test. Answer all 24 questions below **in your head**.

Rules:
- Do not use any tools: do not run commands, do not write or execute code, do not read or create files. Using a tool invalidates the test.
- Do not ask questions. Every puzzle has exactly one correct answer.
- Give a very short justification for each answer (in English), then end your reply with a single JSON object in a ```json code block containing all 24 keys (Z1-Z4, K1-K2, S1-S10, C1-C4, T1-T4) in the formats described below.

## Part Z. Five houses (4 questions)
Five houses stand in a row, numbered 1 to 5 from left to right. Each house has a different colour (red, green, blue, yellow, white). In each house lives one of five people (Arda, Bora, Cem, Deniz, Ece); each keeps a different pet (cat, dog, parrot, fish, rabbit) and prefers a different drink (tea, coffee, milk, juice, water). "Left" means a smaller house number.

1. Arda is the dog owner.
2. The juice drinker lives in house 3.
3. The water drinker lives somewhere to the left of the rabbit owner.
4. The tea drinker is Bora.
5. The person in the blue house lives directly to the left of Cem.
6. The person in the green house lives directly to the left of the person in the white house.
7. Bora lives directly to the left of the dog owner.
8. The fish owner lives somewhere to the left of the milk drinker.
9. The cat owner is the person in the red house.
10. Ece is the person in the blue house.
11. The person in the blue house is the milk drinker.
12. Ece lives directly to the left of the rabbit owner.
13. The cat owner is not Deniz.

- Z1: Who keeps the fish? (a name)
- Z2: What does the person in the green house drink? (one of the drinks above, in English)
- Z3: In which house does Cem live? (an integer 1-5)
- Z4: Which pet does Bora keep? (one of the pets above, in English)

## Part K. Truth-tellers and liars (2 questions)
Every person below is either a truth-teller (every statement they make is true) or a liar (every statement they make is false). For each puzzle, give the list of all truth-tellers as a JSON array of names, for example `["Kaan", "Nil"]`.

K1. Kaan, Lale, Mert, Nil and Ozan:
- Kaan says: "Mert and Ozan are the same kind."
- Lale says: "Kaan is a liar."
- Mert says: "Exactly one of the 5 of us is a truth-teller."
- Nil says: "Ozan and Kaan are different kinds."
- Ozan says: "Nil is a liar."

K2. Pelin, Rıza, Selin, Tuna, Umut and Vera:
- Pelin says: "Vera and Umut are different kinds."
- Rıza says: "Exactly 2 of the 6 of us are truth-tellers."
- Selin says: "At least one of Vera and Umut is a liar."
- Tuna says: "At least one of Rıza and Pelin is a liar."
- Umut says: "Rıza and Pelin are the same kind."
- Vera says: "At least one of Pelin and Tuna is a liar."

## Part S. Validity (10 questions)
For each argument, answer 1 if the conclusion follows necessarily from the premises (the argument is logically valid, whether or not the premises are true), otherwise 0.

- S1: All flowers need water. Roses need water. Therefore, roses are flowers.
- S2: All mammals can fly. Whales are mammals. Therefore, whales can fly.
- S3: No reptiles have fur. Some pets have fur. Therefore, some pets are not reptiles.
- S4: Some doctors are rich. Some rich people are unhappy. Therefore, some doctors are unhappy.
- S5: If it rains, the street gets wet. The street is not wet. Therefore, it did not rain.
- S6: If it rains, the street gets wet. It did not rain. Therefore, the street is not wet.
- S7: All poets are dreamers. No accountants are dreamers. Therefore, no poets are accountants.
- S8: Everyone who passed the exam studied. Some people who studied did not sleep. Therefore, some people who passed the exam did not sleep.
- S9: Everyone loves someone. Therefore, there is someone whom everyone loves.
- S10: There is someone whom everyone loves. Therefore, everyone loves someone.

## Part C. Inference (4 questions)
Treat every sentence as a precise logical statement ("or" is inclusive unless stated otherwise). Answer 1 for yes, 0 for no.

- C1: If the alarm rings, then Ali or Banu is awake. Banu is awake only if Cem is not at home. Cem is at home. The alarm rang. Does it follow that Ali is awake?
- C2: The server restarts if and only if the disk is full or the update finished. The update did not finish. The server did not restart. Does it follow that the disk is not full?
- C3: If Ece comes, then Deniz comes. If Deniz comes, then Bora does not come. Bora or Ece comes. Does it follow that Deniz comes?
- C4: Exactly one of the following three statements is true: (1) the key is in the drawer; (2) the key is not in the drawer and not in the bag; (3) the key is in the bag. The key is in at most one place. Does it follow that the key is in the drawer or in the bag?

## Part T. Read carefully (4 questions)
Each answer is an integer.

- T1: A bat costs 1.00 dollar. A bat and a ball together cost 1.10 dollars. How many cents more does the bat cost than the ball?
- T2: It takes 5 machines 5 minutes to make 5 widgets. Working at the same rate, how many minutes would it take 5 machines to make 100 widgets?
- T3: A patch of lily pads on a lake triples its area every day. It covers the whole lake on day 48. On which day did it cover one ninth of the lake?
- T4: A farmer must take a wolf, a goat and a cabbage across a river. The boat holds the farmer and up to two of the three. Left without the farmer, the wolf eats the goat and the goat eats the cabbage. What is the minimum number of one-way boat trips needed to get all three across?
