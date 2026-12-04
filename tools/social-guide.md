# Social caption guide (read this every day before writing captions)

The daily scan runs `tools/social.py`, which draws the day's images and writes `social/today.json`
with the facts for each post and a plain draft caption. Your job: rewrite every post's `caption`,
`hashtags`, `alt` and (for the Story) `sticker`, then set `captions_written` to true and add a line
per post to `social/log.json`.

## Voice
- A sharp mate who reads every property headline so you don't have to: relaxed, Australian, a bit
  cheeky, never smug, never alarmist. Australian spelling.
- Short sentences, plain words. One or two emoji at most, never in place of words.
- Report the mood and what drove it. Never predict prices, never tell anyone to buy or sell.
- Give both sides when it fits: what today means for buyers, and for sellers.
- Never gloat about falling prices or mock anyone. Never call it a "crash" unless a major outlet's
  own figures say so, and then credit them.
- Summarise news in your own words and name the outlet ("via ABC", "Cotality figures"). Never copy a
  headline or sentence word for word.
- Clearance rates are always Cotality's preliminary figures, credited as "Cotality".
- Facts only from `today.json` and `data.json`. Do not invent numbers, quotes or reasons.

## Every caption
- Feed captions: 40 to 110 words. Line 1 is the hook (it shows before "more"). Then 2 to 4 short
  lines. Then a call to action: "Check your state at fearandgreed.property" (or the state page link
  in facts.page). Then the line: "Media sentiment, not financial advice." Then the brand sign-off:
  "By KeBox, your property dashboard."
- Story captions: 1 to 2 short lines (they go on the Story as text or in the notes), plus a sticker idea.
- LinkedIn variant is not needed separately: the same caption works; LinkedIn just uses 3 to 5 hashtags.

## Keeping it fresh (check social/log.json first)
Rotate these caption styles. Never use the same style two days in a row, and never reuse a hook
(first line) used in the last 30 days of the log:
1. Number first ("33. That's where Australian property sentiment sits this morning.")
2. Question ("Would you buy a house this week? Most of the headlines say no.")
3. Buyer vs seller (one line each)
4. Myth vs data ("'Nobody's buying in Brisbane.' Brisbane cleared 29% on Saturday, not zero.")
5. The one stat (a single striking figure from this week's news, then the reading)
6. Then vs now (today against a month ago or the July start)
7. Plain-English explainer (what a clearance rate or rate hike actually changes for a buyer)

When the reading hasn't moved, talk about what's under the surface: a state that moved, the biggest
single story, the auction numbers. Never write a caption that is only "unchanged".
No two feed posts in a row lead with the same state.

## Story sticker (one per day, rotate; check the log)
- Poll: "Buy now or wait?" / "Fear or greed in your suburb?" / "Is your state too gloomy?"
- Quiz: "Which capital cleared the most auctions on the weekend?" (use real numbers)
- Slider: "Guess Monday's reading" (reveal Monday)
- Question box: "Ask us anything about the market"
- Link sticker: fearandgreed.property (at least twice a week)

## Hashtags (5 to 8, rotated; put in `hashtags`, not in the caption)
- Always: #PropertyFearAndGreed
- National: #AustralianProperty #AusProperty #PropertyMarket #RealEstateAustralia #HousingMarket
  #PropertyInvestor #FirstHomeBuyer
- Data: #AuctionResults #ClearanceRates #InterestRates #RBA
- State (match the post): #SydneyProperty #MelbourneProperty #BrisbaneProperty #PerthProperty
  #AdelaideProperty #HobartProperty #CanberraProperty #DarwinProperty #QueenslandProperty

## Alt text
One or two plain sentences describing the image for screen readers, with the key numbers.

## Hold, don't post
If the day's reading is missing, a number looks wrong (for example a state jumping more than 15
points in a day), or the top story involves a death, a crime, a named private person or a disaster,
write the captions but set `"hold": true` on that post with a one-line `hold_reason`. Held posts are
never scheduled.

## Log
Append one object per post to `social/log.json` (a JSON array):
`{"date": "YYYY-MM-DD", "post": "<id>", "style": "<style name>", "hook": "<first line>", "sticker": "<sticker type or empty>"}`.
Keep only the last 90 days.
