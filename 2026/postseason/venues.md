# Shop the price: Kalshi vs Polymarket US

Pulled 2027-01-01 20:43 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                                | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:------------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Jan 01 04:00 PM | BYU vs Georgia                      | Georgia to win            | 88.8¢  | moneyline   | 89.7¢    | 90.1¢        | 89.2¢            | kalshi     | -1.0%     | -0.5%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | BYU to win                | 11.2¢  | moneyline   | 12.7¢    | 12.6¢        | 11.7¢            | polymarket | -10.9%    | -3.9%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Oklahoma to win           | 54.4¢  | moneyline   | 55.7¢    | 56.7¢        | 54.5¢            | kalshi     | -2.3%     | -0.1%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Wisconsin to win          | 45.6¢  | moneyline   | 48.7¢    | 49.2¢        | 47.0¢            | kalshi     | -6.5%     | -3.1%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Louisiana Tech to win     | 20.6¢  | moneyline   | 21.1¢    | 21.8¢        | 20.3¢            | kalshi     | -2.4%     | +1.4%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Memphis to win            | 79.4¢  | moneyline   | 82.1¢    | 82.2¢        | 80.8¢            | kalshi     | -3.3%     | -1.8%    |
| Jan 02 04:00 PM | Texas vs Wake Forest                | Wake Forest to win        | 39.2¢  | moneyline   | 40.7¢    | 41.1¢        | 39.0¢            | kalshi     | -3.7%     | +0.5%    |
| Jan 02 04:00 PM | Texas vs Wake Forest                | Texas to win              | 60.8¢  | moneyline   | 63.6¢    | 64.6¢        | 62.5¢            | kalshi     | -4.4%     | -2.7%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | North Dakota State to win | 77.9¢  | moneyline   | 78.2¢    | 79.0¢        | 77.4¢            | kalshi     | -0.4%     | +0.7%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 25.5¢        | 23.9¢            | kalshi     | -9.0%     | -7.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | LSU to win                | 70.3¢  | moneyline   | 71.5¢    | 72.3¢        | 70.4¢            | kalshi     | -1.7%     | -0.3%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | Iowa State to win         | 29.7¢  | moneyline   | 32.5¢    | 32.8¢        | 30.9¢            | kalshi     | -8.5%     | -3.9%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | South Dakota State to win | 52.9¢  | moneyline   |          | 56.2¢        | 54.0¢            | polymarket | -5.9%     | -2.1%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | Montana State to win      | 47.1¢  | moneyline   |          | 50.2¢        | 48.0¢            | polymarket | -6.2%     | -1.9%    |
