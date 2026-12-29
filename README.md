# Phantom Cargo: Algoma Central (TSX: ALC)

Stock sites show Algoma Central at 7.6 times earnings. More than half of those earnings were one-time gains. Take them out and it trades at 15.8 times.

**Call: pass at C$34.80. Worth about C$32. I'd buy under C$25.** Priced at the close on December 24, 2026.

[Read the 15-page pitch](Algoma_Central_pitch.pdf) | [Open the Excel model](model/Algoma_model.xlsx)

<p>
<img src="images/cover.png" width="32%" alt="Cover: a lake freighter with half its holds empty">
<img src="images/earnings.png" width="32%" alt="Earnings per share from C$4.58 reported to C$2.20 clean">
<img src="images/value.png" width="32%" alt="Bear, base and bull values against the share price">
</p>

## The argument

1. **The earnings are inflated.** Algoma earned C$4.58 a share in the 12 months to September 30, 2026. C$1.76 of that came from a joint venture selling 51% of the cement ships it fully owned to DP World. Half of that gain is a paper mark-up of the 49% it kept. It all sits inside "earnings from joint ventures", so the screens miss it. GuruFocus has a P/E meant to leave out one-time items, and it still says 7.50. Clean earnings are C$2.20. Add back every bit of bad luck too and it's C$2.55, or 14 times.
2. **The price ran ahead.** The stock rose 86% in a year. Clean 12-month earnings rose 1%.
3. **Free cash flow is counted before buying ships.** The company reported C$667M from 2019 to 2025. After ships, joint ventures, acquisitions and interest, C$42M was left.
4. **The price treats 2026 as a normal year.** At a 7.5% discount rate it needs C$216M of EBITDA a year from the wholly owned ships. Counting a full year of the June 2026 deal and leaving out unpaid bills and deal costs, the last 12 months made C$216M. But the ocean ships spent 44 days in dry-dock through September, against 296 in an average year, and salt and farm cargo were up 31% and 40%. My normal year is C$206M.
5. **The cross-checks agree.** It earns about 9% on equity and trades at 1.33 times book. Net debt went from C$350M at the end of 2023 to C$736M. Two protected American fleets sold for 5.0 times EBITDA (before head office costs) and 5.4 times (after). Measured the same two ways, Algoma's ships are at 7.0 and 7.8 at C$34.80.

| | Bear | Base | Bull |
|---|---|---|---|
| EBITDA, wholly owned ships (C$M) | 170 | 206 | 240 |
| Value per share | C$17 | C$32 | C$46 |

**What to watch:** in early March 2027 the cement gain drops out of the 12-month window. The P/E on those screens then goes from 7.6 to about 11 or 12, even if the price doesn't move.

## Where it's weakest

The base case is only 9% below the price. Use a 7% discount rate and you get C$35. If the ocean ships keep earning what they did last quarter, you get C$37. That's why this is a pass and not a sell. Page 15 of the pitch has the best case against me.

## Run it

```
pip install -r requirements.txt
python model/algoma_model.py
python tests.py
```

| File | What's in it |
|---|---|
| `data/filings.json` | Every filing input, with its source |
| `data/fleet.csv` | All 33 Canadian ships with year built and size |
| `model/assumptions.json` | My judgement calls. Change these first |
| `model/algoma_model.py` | Clean earnings, like-for-like EBITDA, ship replacement cost, valuation, fleet deals |
| `model/Algoma_model.xlsx` | The same model with live formulas |
| `tests.py` | Checks totals against the filings, and Excel against Python |

## Sources

Algoma's annual reports (2019 to 2025), Q3 2026 interim report, 2025 annual information form, 2026 information circular and November 2026 presentation, all from [algonet.com](https://www.algonet.com/investor-relations/). Vessel pages from the same site. Prices from Yahoo Finance. Crop figures from [Statistics Canada](https://www150.statcan.gc.ca/n1/daily-quotidien/261204/dq261204b-eng.htm). Seaway cargo from the [St. Lawrence Seaway Management Corporation](https://greatlakes-seaway.com/wp-content/uploads/2026/12/tonnage2026_11_en.pdf).

Fleet deals: American Steamship from GATX's [news release](https://www.sec.gov/Archives/edgar/data/40211/000004021120000012/exhibit991gatx-2020031.htm) and [2019 10-K](https://www.sec.gov/Archives/edgar/data/40211/000004021120000017/gatx20191231-10k.htm). Overseas Shipholding from its [2023 results](https://www.sec.gov/Archives/edgar/data/75208/000149315224009482/ex99-1.htm) and [closing release](https://www.sec.gov/Archives/edgar/data/75208/000149315224026750/ex99-1.htm). What the stock sites and analysts say: MSN Money, GuruFocus and stocksguide.com, December 2026.

Anything called clean, like for like, normal or worth is my own estimate. Two build years on the company's fleet page don't match other records, and `fleet.csv` notes both.

*Student project by Zihan Khan Majlish, Schulich School of Business. Not investment advice.*
