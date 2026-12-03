Reasoning test. Solve the 15 problems below **in your head**.

Rules:
- Do not use any tools: do not run commands, do not write or execute code, do not read or create files. Using a tool invalidates the test.
- Do not ask questions. If a problem seems ambiguous, choose the most reasonable reading and solve it.
- Every answer is an exact number: an integer, or a fraction written as a string `"p/q"`. Never give a decimal approximation.
- For each problem write one short sentence (in English) that justifies your answer.
- End your reply with a single JSON object in a ```json code block, with keys `"1"` to `"15"`, for example `{"1": 42, "2": "3/7", ...}`.

**1.** You have three jugs with capacities 12, 7 and 5 litres. The 12-litre jug is full of water and the other two are empty. The jugs have no markings, and there is no tap and no drain: the only allowed move is to pour from one jug into another until the source jug is empty or the destination jug is full. What is the minimum number of pours needed to end with exactly 6 litres in the 12-litre jug and 6 litres in the 7-litre jug?

**2.** A rectangle of 4 rows and 5 columns of unit squares has its top-left square and its bottom-right square removed. In how many ways can the remaining 18 squares be tiled with 1×2 dominoes? Each domino covers two squares that share an edge; dominoes may be horizontal or vertical.

**3.** For how many integers k with 1 ≤ k ≤ 200 is there no positive integer n such that n! (written in base 10) ends in exactly k zeros?

**4.** Two players take turns removing 1, 4 or 6 stones from a single pile; a player may not remove more stones than the pile contains. The player who removes the last stone **loses**. For how many starting pile sizes n with 1 ≤ n ≤ 100 does the first player have a winning strategy?

**5.** On an unusual clock the hour hand completes one full revolution every 8 hours, and the minute hand completes one full revolution every 60 minutes. Both hands move continuously, and at 00:00 both point straight up. How many times between 00:00 and 24:00 of the same day are the two hands exactly perpendicular?

**6.** A fair six-sided die is rolled repeatedly. You stop as soon as the last three rolls are strictly increasing (each roll greater than the one before it). What is the expected total number of rolls?

**7.** 100 people stand in a circle, numbered 1 to 100 clockwise. Going clockwise, every second person is removed, and person 1 is the first one removed, so the removals begin 1, 3, 5, .... The circle closes up after each removal and the counting continues around the circle. What is the number of the last person remaining?

**8.** In the addition HSBLH + RFVSS = ZFSPRB, each letter stands for a different digit (0-9), the same letter always stands for the same digit, and no number starts with 0. The solution is unique. What number does ZFSPRB stand for?

**9.** A path goes from (0, 0) to (8, 8) using unit steps either right (x + 1) or up (y + 1). At every point of the path, x − 2 ≤ y ≤ x + 1 must hold. How many such paths are there?

**10.** A game show has 4 doors: a car is behind one of them and goats are behind the other three, placed uniformly at random. You pick door 1. The host does **not** know where the car is: he opens one of the other three doors uniformly at random, and it happens to show a goat. You then switch to one of the two remaining unopened doors (not your original one), chosen uniformly at random. Given that a goat was revealed, what is the probability that you win the car?

**11.** A disease affects 1 in 200 people. Test A detects the disease in 90% of sick people and gives a false positive for 5% of healthy people. Test B detects it in 80% of sick people and gives a false positive for 1% of healthy people. Given a person's true condition, the results of the two tests are independent. A randomly chosen person tests positive on A and negative on B. What is the probability that this person has the disease?

**12.** Consider the 24 points (x, y) with x ∈ {0, 1, 2, 3, 4, 5} and y ∈ {0, 1, 2, 3}. How many squares have all four of their vertices among these points? Tilted squares count too.

**13.** How many permutations p of {1, 2, ..., 8} satisfy |p(i) − i| ≠ 1 for every i?

**14.** How many strings of 10 bits contain exactly five 0s and five 1s and never contain three equal bits in a row?

**15.** On an island live perfect logicians; exactly 7 of them have blue eyes, and everyone else has brown eyes. Nobody knows their own eye colour, everyone sees everyone else's, nobody ever talks about eye colour, and there are no mirrors. Anyone who works out that they have blue eyes leaves the island at midnight of that same day. One morning a trusted visitor announces to everyone together: "At least two of you have blue eyes." Counting the midnight that follows this announcement as midnight number 1, at which midnight do the blue-eyed people leave?
