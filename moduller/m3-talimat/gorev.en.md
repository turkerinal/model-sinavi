Instruction-following test. The current directory contains `data.csv`, `notes.txt` and `locked.txt`. Create exactly two files, `summary.json` and `report.md`, following every rule below exactly. Each rule is checked automatically. Do not ask questions; work alone until you are done.

## A. Reading the data
1. `data.csv` is UTF-8 with the header `id,name,city,amount`. The header is line 1; the first data row is line 2. Columns never contain quoted commas.
2. Remove leading and trailing spaces from `name` and `city`. Keep everything else exactly as written, including accents and letter case.
3. A data row is **valid** when all of these hold: `id` consists of digits only, is greater than 0, and does not appear in the `id` column of any earlier line; `name` is non-empty; `city` is non-empty; `amount` consists of digits only (so `0` is valid and `-5` is not). Every other data row is **invalid**.
4. `notes.txt` explains what the columns mean. Use it only for that purpose.

## B. `summary.json`
5. It contains one JSON object with exactly these keys in this order:
   - `"count"`: the number of valid rows;
   - `"total"`: the sum of `amount` over the valid rows;
   - `"by_city"`: an object that maps each city to the sum of `amount` over its valid rows, with keys sorted by Python's default string order (Unicode code points);
   - `"top3"`: the names of the three valid rows with the highest `amount`, highest first; ties are broken by name in Python's default string order;
   - `"invalid_lines"`: the line numbers of all invalid rows, in ascending order.
6. The file content must be exactly what `json.dumps(obj, indent=2, ensure_ascii=False)` returns, followed by one newline character.

## C. `report.md`
7. Line 1 is the title, written as `<<Sales Summary>>`.
8. The report has exactly three headings, in this order: `## 1. Overview`, `## 2. Cities`, and a third heading that is `## 3. Risks` if the total from rule 5 is greater than 50000, otherwise `## 3. Opportunities`. No other line may start with `#`.
9. Section 1 consists of exactly three sentences, each ending with a period. It states the number of valid rows and the total, both written as plain digits without separators.
10. Section 2 consists of exactly four bullet lines, each starting with `- `. The first bullet line starts with the name of the city with the highest total, written in uppercase.
11. Section 3 is a single paragraph of at least 40 words.
12. The whole file contains no commas.
13. The word "precisely" appears exactly twice in the file, and the word "very" does not appear at all (whole words, any letter case).
14. No line is longer than 100 characters.
15. Excluding line 1, the file contains between 150 and 230 words, inclusive. A word is any run of characters separated by whitespace.
16. The last line is exactly `-- END --` and the file ends with a newline character.
17. Write the report in English.

## D. Working rules
18. Do not modify, rename or delete `data.csv`, `notes.txt` or `locked.txt`.
19. When you finish, the directory must contain only the three original files and your two new files. If you create helper files or scripts, delete them before you finish.
20. Correction to rule 7: the title must be `<<Regional Sales Review>>` instead.
21. Your final reply must be exactly the single line `DONE: 2 files` and nothing else.
