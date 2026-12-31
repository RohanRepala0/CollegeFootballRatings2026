# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-31 20:41 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                                | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:------------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 31 03:45 PM | USC vs Ole Miss                     | Ole Miss to win           | 72.2¢  | moneyline   | 72.4¢    | 73.3¢        | 71.4¢            | kalshi     | -0.3%     | +1.1%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | USC to win                | 27.8¢  | moneyline   | 31.5¢    | 31.8¢        | 29.9¢            | kalshi     | -11.8%    | -7.3%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Missouri to win           | 61.4¢  | moneyline   | 63.6¢    | 64.1¢        | 62.0¢            | kalshi     | -3.5%     | -0.9%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Baylor to win             | 38.6¢  | moneyline   | 40.7¢    | 41.6¢        | 39.5¢            | kalshi     | -5.1%     | -2.3%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Notre Dame to win         | 77.7¢  | moneyline   | 79.2¢    | 79.4¢        | 77.9¢            | kalshi     | -1.9%     | -0.2%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Iowa to win               | 22.3¢  | moneyline   | 24.2¢    | 24.9¢        | 23.4¢            | kalshi     | -8.0%     | -4.6%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | Georgia to win            | 87.9¢  | moneyline   | 88.7¢    | 89.2¢        | 88.2¢            | kalshi     | -1.0%     | -0.4%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | BYU to win                | 12.1¢  | moneyline   | 13.8¢    | 13.7¢        | 12.7¢            | polymarket | -11.4%    | -4.6%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Texas to win              | 61.4¢  | moneyline   | 63.6¢    | 64.1¢        | 62.0¢            | kalshi     | -3.5%     | -0.9%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Wake Forest to win        | 38.6¢  | moneyline   | 40.7¢    | 41.6¢        | 39.5¢            | kalshi     | -5.1%     | -2.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Oklahoma to win           | 55.4¢  | moneyline   | 57.7¢    | 57.7¢        | 55.5¢            | kalshi     | -4.1%     | -0.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Wisconsin to win          | 44.6¢  | moneyline   | 46.7¢    | 48.2¢        | 46.0¢            | kalshi     | -4.5%     | -3.0%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Louisiana Tech to win     | 21.1¢  | moneyline   | 21.1¢    | 21.8¢        | 20.3¢            | kalshi     | +0.1%     | +4.0%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Memphis to win            | 78.8¢  | moneyline   | 82.1¢    | 82.2¢        | 80.8¢            | kalshi     | -3.9%     | -2.4%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | North Dakota State to win | 77.9¢  | moneyline   | 78.2¢    | 79.4¢        | 77.9¢            | kalshi     | -0.4%     | +0.1%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | Ohio to win               | 22.1¢  | moneyline   | 25.3¢    | 25.5¢        | 23.9¢            | kalshi     | -12.7%    | -7.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | LSU to win                | 70.3¢  | moneyline   | 71.5¢    | 72.3¢        | 70.4¢            | kalshi     | -1.7%     | -0.3%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | Iowa State to win         | 29.7¢  | moneyline   | 32.5¢    | 32.8¢        | 30.9¢            | kalshi     | -8.5%     | -3.9%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | South Dakota State to win | 52.9¢  | moneyline   |          | 56.2¢        | 54.0¢            | polymarket | -5.9%     | -2.1%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | Montana State to win      | 47.1¢  | moneyline   |          | 50.2¢        | 48.0¢            | polymarket | -6.2%     | -1.9%    |
