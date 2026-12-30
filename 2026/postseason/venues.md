# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-30 13:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                                | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:------------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 30 11:30 AM | Louisville vs Auburn                | Louisville to win         | 18.8¢  | moneyline   | 18.0¢    | 19.1¢        | 17.8¢            | kalshi     | +4.2%     | +5.3%    |
| Dec 30 11:30 AM | Louisville vs Auburn                | Auburn to win             | 81.2¢  | moneyline   | 84.9¢    | 84.5¢        | 83.3¢            | polymarket | -3.9%     | -2.4%    |
| Dec 30 03:00 PM | Penn State vs Kentucky              | Kentucky to win           | 56.7¢  | moneyline   | 55.7¢    | 56.7¢        | 54.5¢            | kalshi     | +1.7%     | +4.0%    |
| Dec 30 03:00 PM | Penn State vs Kentucky              | Penn State to win         | 43.3¢  | moneyline   | 48.7¢    | 49.2¢        | 47.0¢            | kalshi     | -11.2%    | -7.9%    |
| Dec 30 07:30 PM | Miami vs Utah                       | Utah to win               | 50.4¢  | moneyline   | 51.7¢    | 52.2¢        | 50.0¢            | kalshi     | -2.5%     | +0.9%    |
| Dec 30 07:30 PM | Miami vs Utah                       | Miami to win              | 49.5¢  | moneyline   | 52.8¢    | 53.8¢        | 51.5¢            | kalshi     | -6.1%     | -3.8%    |
| Dec 31 12:00 PM | Florida vs Nebraska                 | Florida to win            | 55.4¢  | moneyline   | 57.7¢    | 57.7¢        | 55.5¢            | kalshi     | -4.0%     | -0.2%    |
| Dec 31 12:00 PM | Florida vs Nebraska                 | Nebraska to win           | 44.6¢  | moneyline   | 46.7¢    | 48.2¢        | 46.0¢            | kalshi     | -4.6%     | -3.1%    |
| Dec 31 02:00 PM | SMU vs UCLA                         | SMU to win                | 30.9¢  | moneyline   | 28.4¢    | 28.6¢        | 26.9¢            | kalshi     | +8.9%     | +14.8%   |
| Dec 31 02:00 PM | SMU vs UCLA                         | UCLA to win               | 69.1¢  | moneyline   | 75.3¢    | 76.1¢        | 74.4¢            | kalshi     | -8.3%     | -7.1%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | Ole Miss to win           | 61.4¢  | moneyline   | 62.7¢    | 64.6¢        | 62.5¢            | kalshi     | -2.0%     | -1.7%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | USC to win                | 38.6¢  | moneyline   | 40.7¢    | 41.1¢        | 39.0¢            | kalshi     | -5.1%     | -1.0%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Missouri to win           | 57.5¢  | moneyline   | 58.7¢    | 60.2¢        | 58.0¢            | kalshi     | -2.0%     | -0.8%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Baylor to win             | 42.5¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | -5.0%     | -2.4%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Notre Dame to win         | 77.7¢  | moneyline   | 79.2¢    | 79.9¢        | 78.4¢            | kalshi     | -1.9%     | -0.8%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Iowa to win               | 22.3¢  | moneyline   | 24.2¢    | 24.4¢        | 22.9¢            | kalshi     | -8.0%     | -2.4%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | Georgia to win            | 87.9¢  | moneyline   | 88.7¢    | 88.7¢        | 87.7¢            | polymarket | -0.9%     | +0.1%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | BYU to win                | 12.1¢  | moneyline   | 13.8¢    | 14.2¢        | 13.2¢            | kalshi     | -12.0%    | -8.3%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Texas to win              | 61.4¢  | moneyline   | 62.7¢    | 63.6¢        | 61.5¢            | kalshi     | -2.0%     | -0.1%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Wake Forest to win        | 38.6¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -7.4%     | -3.5%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Wisconsin to win          | 44.6¢  | moneyline   | 45.7¢    | 46.7¢        | 44.5¢            | kalshi     | -2.4%     | +0.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Oklahoma to win           | 55.4¢  | moneyline   | 58.7¢    | 59.2¢        | 57.0¢            | kalshi     | -5.7%     | -2.9%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Louisiana Tech to win     | 22.3¢  | moneyline   | 23.2¢    | 22.8¢        | 21.3¢            | polymarket | -2.3%     | +4.4%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Memphis to win            | 77.7¢  | moneyline   | 80.2¢    | 81.3¢        | 79.8¢            | kalshi     | -3.1%     | -2.7%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | North Dakota State to win | 77.9¢  | moneyline   | 78.2¢    | 79.0¢        | 77.4¢            | kalshi     | -0.4%     | +0.7%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | Ohio to win               | 22.1¢  | moneyline   | 25.3¢    | 25.5¢        | 23.9¢            | kalshi     | -12.7%    | -7.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | LSU to win                | 70.3¢  | moneyline   | 71.5¢    | 71.8¢        | 69.9¢            | kalshi     | -1.7%     | +0.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | Iowa State to win         | 29.7¢  | moneyline   | 32.5¢    | 33.4¢        | 31.4¢            | kalshi     | -8.5%     | -5.4%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | South Dakota State to win | 52.9¢  | moneyline   |          | 55.7¢        | 53.5¢            | polymarket | -5.1%     | -1.2%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | Montana State to win      | 47.1¢  | moneyline   |          | 51.2¢        | 49.0¢            | polymarket | -8.1%     | -3.9%    |
