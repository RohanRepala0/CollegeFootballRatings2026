# College Football Playoff: fair odds

Built Thu Dec 24, 11:18 PM ET from 200,000 simulated brackets. Fair odds are the price at which a bet breaks even, with no margin. **Kalshi** shows the bid–ask when this was built.

## How it is built

- **Quarterfinals:** every book's moneyline with its margin removed (additive), combined by averaging log-odds. On 2022–2026 closing lines that combination scored at least as well as any single book and the additive de-vig beat the proportional one ([odds report](../../reports/odds_2026-12-25.md)). The Fiesta Bowl has no moneyline yet, so it uses the consensus spread. Kalshi's own game price is shown beside it as a second venue, not mixed in.
- **Semifinals and final (no lines yet):** a neutral-site line from *market ratings*, one number per team fit to every FBS closing spread of 2026 (recent weeks weighted more), each quarterfinal pair anchored to its own line, then blended with SP+ at the production weight (96% market).
- **Line error:** refit before each of Weeks 6–14, the ratings predicted the next week's closing spreads within 4.3 points (RMSE, 503 games, bias -0.01). Each simulated bracket draws every team's error once.
- **Line to win chance:** a curve fit to the books' de-vigged moneylines against their own spreads, 2022–2026 (a 7-point favorite wins 69%).

## Bracket

| Quarterfinal | Matchup | Line | Each book | Combined | Kalshi | From |
|---|---|---|---|---:|---|---|
| Peach Bowl | Georgia vs BYU | Georgia −17.25 | Bovada 87.9%, DraftKings 87.9% | Georgia 87.9% | 86–87¢ | consensus of 2 books moneyline |
| Rose Bowl | Wake Forest vs Texas | Texas −3 | DraftKings 39.6% | Wake Forest 39.6% | 39–40¢ | DraftKings moneyline |
| Cotton Bowl | Notre Dame vs Iowa | Notre Dame −10 | DraftKings 77.1% | Notre Dame 77.1% | 75–76¢ | DraftKings moneyline |
| Fiesta Bowl | Utah vs Miami | Miami −1 | no moneyline | Utah 47.1% | 47–49¢ | consensus spread through the curve |

Semifinals: Orange Bowl (Jan 14): Peach Bowl winner vs Rose Bowl winner; Sugar Bowl (Jan 15): Cotton Bowl winner vs Fiesta Bowl winner. No reseeding. Championship: Jan 25, Las Vegas.

## Team odds

| Team | Rating | Semifinal | Kalshi | Final | Fair | Kalshi | Title | Fair | Kalshi |
|---|---:|---:|---|---:|---:|---|---:|---:|---|
| Georgia | +31.3 | 88.0% | 87–88¢ | 70.7% | -242 | 67–68¢ | 50.4% | -102 | 48–49¢ |
| Notre Dame | +25.8 | 77.1% | 76–77¢ | 49.4% | +102 | 50–51¢ | 22.5% | +345 | 21–22¢ |
| Miami | +20.7 | 53.0% | 51–52¢ | 22.8% | +338 | 22–23¢ | 7.8% | +1178 | 7–8¢ |
| Texas | +19.5 | 60.4% | 60–61¢ | 16.1% | +520 | 20–21¢ | 6.9% | +1353 | 9–10¢ |
| Utah | +19.7 | 47.0% | 48–49¢ | 19.1% | +424 | 16–17¢ | 6.0% | +1553 | 4–5¢ |
| Wake Forest | +16.5 | 39.6% | 39–40¢ | 8.5% | +1073 | 9–11¢ | 3.0% | +3213 | 4–5¢ |
| Iowa | +15.8 | 22.9% | 23–24¢ | 8.6% | +1060 | 10–11¢ | 2.1% | +4776 | 2–3¢ |
| BYU | +14.0 | 12.0% | 13–14¢ | 4.6% | +2063 | 4–5¢ | 1.3% | +7490 | 1–2¢ |

Rating: market rating in points per game against an average FBS team, after the quarterfinal anchor. Neutral-site lines in the next table are their differences blended with SP+.

## Title-game matchups

| Title game | Line | Matchup | Fair | Kalshi | First team wins it | Fair | Second team wins it | Fair |
|---|---|---:|---:|---|---:|---:|---:|---:|
| Georgia vs Notre Dame | Georgia −5.7 | 34.9% | +186 | 35–36¢ | Georgia 22.5% | +345 | Notre Dame 12.4% | +704 |
| Georgia vs Miami | Georgia −10.5 | 16.1% | +520 | 14–16¢ | Georgia 12.2% | +722 | Miami 4.0% | +2427 |
| Georgia vs Utah | Georgia −11.5 | 13.6% | +637 | 11–12¢ | Georgia 10.6% | +845 | Utah 3.0% | +3255 |
| Texas vs Notre Dame | Notre Dame −6.0 | 8.0% | +1144 | 9–10¢ | Texas 2.8% | +3520 | Notre Dame 5.3% | +1795 |
| Georgia vs Iowa | Georgia −15.5 | 6.1% | +1535 | 6–7¢ | Georgia 5.1% | +1845 | Iowa 1.0% | +10172 |
| Wake Forest vs Notre Dame | Notre Dame −8.9 | 4.2% | +2279 | 4–5¢ | Wake Forest 1.2% | +8213 | Notre Dame 3.0% | +3232 |
| Texas vs Miami | Miami −1.2 | 3.7% | +2594 | 4–5¢ | Texas 1.8% | +5548 | Miami 1.9% | +5051 |
| Texas vs Utah | Utah −0.2 | 3.0% | +3225 | 3–4¢ | Texas 1.5% | +6582 | Utah 1.5% | +6518 |
| BYU vs Notre Dame | Notre Dame −11.5 | 2.3% | +4311 | 1–2¢ | BYU 0.5% | +20041 | Notre Dame 1.8% | +5548 |
| Wake Forest vs Miami | Miami −4.1 | 1.9% | +5053 | 2–3¢ | Wake Forest 0.7% | +13278 | Miami 1.2% | +8282 |
| Wake Forest vs Utah | Utah −3.0 | 1.6% | +5999 | 1–2¢ | Wake Forest 0.7% | +14748 | Utah 1.0% | +10252 |
| Texas vs Iowa | Texas −3.8 | 1.4% | +7175 | 1–2¢ | Texas 0.9% | +11630 | Iowa 0.5% | +19057 |
| BYU vs Miami | Miami −6.7 | 1.1% | +9246 | 0–1¢ | BYU 0.3% | +29530 | Miami 0.7% | +13552 |
| BYU vs Utah | Utah −5.6 | 0.9% | +11111 | 0–1¢ | BYU 0.3% | +33233 | Utah 0.6% | +16792 |
| Wake Forest vs Iowa | Wake Forest −0.9 | 0.7% | +13441 | 0–1¢ | Wake Forest 0.4% | +25281 | Iowa 0.3% | +28928 |
| BYU vs Iowa | Iowa −1.7 | 0.4% | +25249 | 0–1¢ | BYU 0.2% | +54396 | Iowa 0.2% | +47293 |

## Kalshi contracts that clear the bar

The same bar as the game picks: at least +2% EV after Kalshi's fee (0.07 × p × (1 − p)), the model's chance beating the cost by 1.5 points, and 50 contracts at the price. Futures also have to clear it with the multiplicative de-vig, because that one modeling choice moves these odds by as much as the edges themselves (Georgia's title chance: 50.4% vs 48.3%).

| Market | Contract | Side | Price | Model | Edge | EV |
|---|---|---|---:|---:|---:|---:|
| final | Texas | NO | 80¢ | 83.9% | +2.7 pts | +3.4% |

Closest misses (50+ contracts at the price):

| Market | Contract | Side | Price | Model | Edge | EV | EV, other de-vig |
|---|---|---|---:|---:|---:|---:|---:|
| title | Utah | YES | 5¢ | 6.0% | +0.7 pts | +13.5% | +21.4% |
| matchup | Georgia vs Utah | YES | 12¢ | 13.6% | +0.8 pts | +6.5% | +5.4% |
| final | Utah | YES | 17¢ | 19.1% | +1.1 pts | +6.2% | +8.6% |
| final | Georgia | YES | 68¢ | 70.7% | +1.2 pts | +1.7% | -1.6% |
| title | Texas | NO | 91¢ | 93.1% | +1.5 pts | +1.7% | +1.2% |
| final | Iowa | NO | 90¢ | 91.4% | +0.7 pts | +0.8% | +0.2% |

## Posted futures

Frozen when posted (`futures.csv`), 1 unit each, graded as the bracket plays out.

| Posted | Bet | Side | Price | Model | Other de-vig | EV | Result | Units |
|---|---|---|---:|---:|---:|---:|---|---:|
| Dec 24 | Texas misses the title game | NO | 80¢ | 83.9% | 83.0% | +3.4% | pending |  |
