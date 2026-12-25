# College Football Playoff: fair odds

Built Thu Dec 24, 10:39 PM ET from 200,000 simulated brackets. Fair odds are the price at which a bet breaks even, with no margin. **Kalshi** shows the bid–ask when this was built.

## How it is built

- **Quarterfinals:** each team's chance from DraftKings' moneyline with the margin removed (graded walk-forward 2022–2026, it ties our model and is better calibrated for underdogs); the Fiesta Bowl, which has no moneyline yet, from its spread.
- **Semifinals and final (no lines yet):** a neutral-site line from *market ratings*, one number per team fit to every FBS closing spread of 2026 (recent weeks weighted more), each quarterfinal pair anchored to its own line, then blended with SP+ at the production weight (96% market).
- **Line error:** refit before each of Weeks 6–14, the ratings predicted the next week's closing spreads within 4.3 points (RMSE, 503 games, bias -0.01). Each simulated bracket draws every team's error once.
- **Line to win chance:** a curve fit to the books' de-vigged moneylines against their own spreads, 2022–2026 (a 7-point favorite wins 68%).

## Bracket

| Quarterfinal | Matchup | Line | Win chance | From |
|---|---|---|---:|---|
| Peach Bowl | Georgia vs BYU | Georgia −17.25 | Georgia 86.3% | DraftKings moneyline |
| Rose Bowl | Wake Forest vs Texas | Texas −3 | Wake Forest 40.0% | DraftKings moneyline |
| Cotton Bowl | Notre Dame vs Iowa | Notre Dame −10 | Notre Dame 76.0% | DraftKings moneyline |
| Fiesta Bowl | Utah vs Miami | Miami −1 | Utah 47.4% | line through the curve |

Semifinals: Orange Bowl (Jan 14): Peach Bowl winner vs Rose Bowl winner; Sugar Bowl (Jan 15): Cotton Bowl winner vs Fiesta Bowl winner. No reseeding. Championship: Jan 25, Las Vegas.

## Team odds

| Team | Rating | Semifinal | Kalshi | Final | Fair | Kalshi | Title | Fair | Kalshi |
|---|---:|---:|---|---:|---:|---|---:|---:|---|
| Georgia | +31.3 | 86.4% | 87–88¢ | 67.7% | -210 | 67–68¢ | 47.4% | +111 | 48–49¢ |
| Notre Dame | +25.8 | 76.0% | 76–77¢ | 47.8% | +109 | 50–51¢ | 22.4% | +347 | 21–22¢ |
| Miami | +20.7 | 52.7% | 51–53¢ | 23.2% | +332 | 22–23¢ | 8.4% | +1088 | 7–8¢ |
| Texas | +19.5 | 60.0% | 60–61¢ | 17.4% | +475 | 20–21¢ | 7.6% | +1219 | 9–10¢ |
| Utah | +19.7 | 47.3% | 48–49¢ | 19.7% | +407 | 16–17¢ | 6.7% | +1395 | 4–5¢ |
| Wake Forest | +16.5 | 40.0% | 39–40¢ | 9.6% | +946 | 9–11¢ | 3.5% | +2740 | 4–5¢ |
| Iowa | +15.8 | 24.0% | 23–24¢ | 9.3% | +975 | 10–11¢ | 2.4% | +4009 | 2–3¢ |
| BYU | +14.0 | 13.6% | 13–14¢ | 5.3% | +1777 | 4–5¢ | 1.6% | +6077 | 1–2¢ |

Rating: market rating in points per game against an average FBS team, after the quarterfinal anchor. Neutral-site lines in the next table are their differences blended with SP+.

## Title-game matchups

| Title game | Line | Matchup | Fair | Kalshi | First team wins it | Fair | Second team wins it | Fair |
|---|---|---:|---:|---|---:|---:|---:|---:|
| Georgia vs Notre Dame | Georgia −5.7 | 32.3% | +209 | 35–36¢ | Georgia 20.5% | +388 | Notre Dame 11.9% | +744 |
| Georgia vs Miami | Georgia −10.5 | 15.7% | +539 | 14–16¢ | Georgia 11.5% | +769 | Miami 4.1% | +2311 |
| Georgia vs Utah | Georgia −11.5 | 13.4% | +645 | 11–12¢ | Georgia 10.2% | +880 | Utah 3.2% | +3004 |
| Texas vs Notre Dame | Notre Dame −6.0 | 8.4% | +1096 | 9–10¢ | Texas 3.0% | +3259 | Notre Dame 5.4% | +1757 |
| Georgia vs Iowa | Georgia −15.5 | 6.3% | +1491 | 6–7¢ | Georgia 5.2% | +1836 | Iowa 1.1% | +8841 |
| Wake Forest vs Notre Dame | Notre Dame −8.9 | 4.6% | +2095 | 4–5¢ | Wake Forest 1.4% | +7218 | Notre Dame 3.2% | +3035 |
| Texas vs Miami | Miami −1.2 | 4.0% | +2369 | 4–5¢ | Texas 2.0% | +5020 | Miami 2.1% | +4670 |
| Texas vs Utah | Utah −0.2 | 3.4% | +2878 | 3–4¢ | Texas 1.7% | +5892 | Utah 1.7% | +5822 |
| BYU vs Notre Dame | Notre Dame −11.5 | 2.5% | +3838 | 1–2¢ | BYU 0.6% | +16443 | Notre Dame 1.9% | +5068 |
| Wake Forest vs Miami | Miami −4.1 | 2.2% | +4406 | 2–3¢ | Wake Forest 0.9% | +11316 | Miami 1.3% | +7343 |
| Wake Forest vs Utah | Utah −3.0 | 1.9% | +5191 | 1–2¢ | Wake Forest 0.8% | +12542 | Utah 1.1% | +8999 |
| Texas vs Iowa | Texas −3.8 | 1.6% | +6060 | 1–2¢ | Texas 1.0% | +10068 | Iowa 0.6% | +15525 |
| BYU vs Miami | Miami −6.7 | 1.2% | +7997 | 0–1¢ | BYU 0.4% | +24350 | Miami 0.8% | +12007 |
| BYU vs Utah | Utah −5.6 | 1.1% | +9379 | 0–1¢ | BYU 0.4% | +26638 | Utah 0.7% | +14584 |
| Wake Forest vs Iowa | Wake Forest −0.9 | 0.9% | +11073 | 0–1¢ | Wake Forest 0.5% | +20392 | Iowa 0.4% | +24470 |
| BYU vs Iowa | Iowa −1.7 | 0.5% | +19920 | 0–1¢ | BYU 0.2% | +43097 | Iowa 0.3% | +37213 |

## Kalshi contracts that clear the bar

The same bar as the game picks: at least +2% EV after Kalshi's fee (0.07 × p × (1 − p)), the model's chance beating the cost by 1.5 points, and 50 contracts at the price. Futures compound the model's errors across rounds, and Kalshi's futures prices sit within a few points of these odds almost everywhere, so treat them as small, not as locks.

| Market | Contract | Side | Price | Model | Edge | EV |
|---|---|---|---:|---:|---:|---:|
| final | Utah | YES | 17¢ | 19.7% | +1.7 pts | +9.7% |

Closest misses:

| Market | Contract | Side | Price | Model | Edge | EV |
|---|---|---|---:|---:|---:|---:|
| title | Utah | YES | 5¢ | 6.7% | +1.4 pts | +25.5% |
| matchup | BYU vs Notre Dame | YES | 2¢ | 2.5% | +0.4 pts | +18.8% |
| matchup | BYU vs Miami | YES | 1¢ | 1.2% | +0.2 pts | +15.5% |
| matchup | Georgia vs Utah | YES | 12¢ | 13.4% | +0.7 pts | +5.4% |
| final | Texas | NO | 80¢ | 82.6% | +1.5 pts | +1.8% |
| matchup | Georgia vs Notre Dame | NO | 65¢ | 67.7% | +1.1 pts | +1.6% |
