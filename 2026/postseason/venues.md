# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-31 13:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                                | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:------------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 31 12:00 PM | Florida vs Nebraska                 | Florida to win            | 55.4¢  | moneyline   | 57.7¢    | 58.2¢        | 56.0¢            | kalshi     | -4.0%     | -1.1%    |
| Dec 31 12:00 PM | Florida vs Nebraska                 | Nebraska to win           | 44.6¢  | moneyline   | 46.7¢    | 47.7¢        | 45.5¢            | kalshi     | -4.6%     | -2.0%    |
| Dec 31 02:00 PM | SMU vs UCLA                         | UCLA to win               | 76.8¢  | moneyline   | 79.2¢    | 79.9¢        | 78.4¢            | kalshi     | -3.0%     | -2.0%    |
| Dec 31 02:00 PM | SMU vs UCLA                         | SMU to win                | 23.2¢  | moneyline   | 24.2¢    | 24.9¢        | 23.4¢            | kalshi     | -4.4%     | -0.8%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | Ole Miss to win           | 62.8¢  | moneyline   | 64.6¢    | 65.6¢        | 63.5¢            | kalshi     | -2.9%     | -1.1%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | USC to win                | 37.2¢  | moneyline   | 39.6¢    | 40.1¢        | 38.0¢            | kalshi     | -6.1%     | -2.0%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Baylor to win             | 43.4¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | -3.0%     | -0.3%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Missouri to win           | 56.6¢  | moneyline   | 59.7¢    | 60.2¢        | 58.0¢            | kalshi     | -5.2%     | -2.4%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Notre Dame to win         | 77.7¢  | moneyline   | 79.2¢    | 79.9¢        | 78.4¢            | kalshi     | -1.9%     | -0.8%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Iowa to win               | 22.3¢  | moneyline   | 24.2¢    | 24.9¢        | 23.4¢            | kalshi     | -8.0%     | -4.6%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | Georgia to win            | 87.9¢  | moneyline   | 88.7¢    | 89.2¢        | 88.2¢            | kalshi     | -1.0%     | -0.4%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | BYU to win                | 12.1¢  | moneyline   | 13.8¢    | 13.7¢        | 12.7¢            | polymarket | -11.4%    | -4.6%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Texas to win              | 61.4¢  | moneyline   | 62.7¢    | 63.6¢        | 61.5¢            | kalshi     | -2.0%     | -0.1%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Wake Forest to win        | 38.6¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -7.4%     | -3.5%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Wisconsin to win          | 43.4¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | -3.0%     | -0.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Oklahoma to win           | 56.6¢  | moneyline   | 59.7¢    | 60.2¢        | 58.0¢            | kalshi     | -5.2%     | -2.4%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Louisiana Tech to win     | 21.7¢  | moneyline   | 22.2¢    | 21.8¢        | 20.3¢            | polymarket | -0.2%     | +6.8%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Memphis to win            | 78.3¢  | moneyline   | 82.1¢    | 82.2¢        | 80.8¢            | kalshi     | -4.6%     | -3.1%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | North Dakota State to win | 77.9¢  | moneyline   | 78.2¢    | 79.4¢        | 77.9¢            | kalshi     | -0.4%     | +0.1%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | Ohio to win               | 22.1¢  | moneyline   | 25.3¢    | 25.5¢        | 23.9¢            | kalshi     | -12.7%    | -7.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | LSU to win                | 70.3¢  | moneyline   | 71.5¢    | 72.3¢        | 70.4¢            | kalshi     | -1.7%     | -0.3%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | Iowa State to win         | 29.7¢  | moneyline   | 32.5¢    | 33.4¢        | 31.4¢            | kalshi     | -8.5%     | -5.4%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | South Dakota State to win | 52.9¢  | moneyline   |          | 55.7¢        | 53.5¢            | polymarket | -5.1%     | -1.2%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | Montana State to win      | 47.1¢  | moneyline   |          | 52.2¢        | 50.0¢            | polymarket | -9.9%     | -5.8%    |
