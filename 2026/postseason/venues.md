# Shop the price: Kalshi vs Polymarket US

Pulled 2027-01-02 13:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                                | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:------------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Wisconsin to win          | 48.9¢  | moneyline   | 50.7¢    | 51.7¢        | 49.5¢            | kalshi     | -3.7%     | -1.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Oklahoma to win           | 51.1¢  | moneyline   | 53.8¢    | 54.2¢        | 52.0¢            | kalshi     | -4.9%     | -1.7%    |
| Jan 02 04:00 PM | Texas vs Wake Forest                | Texas to win              | 62.8¢  | moneyline   | 63.6¢    | 64.6¢        | 62.5¢            | kalshi     | -1.4%     | +0.4%    |
| Jan 02 04:00 PM | Texas vs Wake Forest                | Wake Forest to win        | 37.2¢  | moneyline   | 40.7¢    | 41.1¢        | 39.0¢            | kalshi     | -8.5%     | -4.5%    |
| Jan 02 04:00 PM | Memphis vs Louisiana Tech           | Memphis to win            | 81.7¢  | moneyline   | 84.0¢    | 84.1¢        | 82.8¢            | kalshi     | -2.7%     | -1.3%    |
| Jan 02 04:00 PM | Memphis vs Louisiana Tech           | Louisiana Tech to win     | 18.3¢  | moneyline   | 19.0¢    | 19.6¢        | 18.3¢            | kalshi     | -4.0%     | -0.2%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | North Dakota State to win | 78.2¢  | moneyline   | 78.2¢    | 79.4¢        | 77.9¢            | kalshi     | -0.0%     | +0.5%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | Ohio to win               | 21.8¢  | moneyline   | 24.2¢    | 24.9¢        | 23.4¢            | kalshi     | -10.1%    | -6.8%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | LSU to win                | 69.5¢  | moneyline   | 71.5¢    |              |                  | kalshi     | -2.7%     |          |
| Jan 02 07:30 PM | Iowa State vs LSU                   | Iowa State to win         | 30.5¢  | moneyline   | 32.5¢    |              |                  | kalshi     | -6.2%     |          |
| Jan 02 07:50 PM | Iowa State vs LSU                   | LSU to win                | 69.5¢  | moneyline   |          | 72.3¢        | 70.4¢            | polymarket | -3.9%     | -1.3%    |
| Jan 02 07:50 PM | Iowa State vs LSU                   | Iowa State to win         | 30.5¢  | moneyline   |          | 32.8¢        | 30.9¢            | polymarket | -7.1%     | -1.5%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | Montana State to win      | 47.1¢  | moneyline   |          | 50.2¢        | 48.0¢            | polymarket | -6.2%     | -1.9%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | South Dakota State to win | 52.9¢  | moneyline   |          | 56.7¢        | 54.5¢            | polymarket | -6.8%     | -3.0%    |
| Jan 15 07:30 PM | Notre Dame vs Utah                  | Notre Dame to win         | 66.5¢  | moneyline   | 68.5¢    | 69.4¢        | 67.5¢            | kalshi     | -3.0%     | -1.5%    |
| Jan 15 07:30 PM | Notre Dame vs Utah                  | Utah to win               | 33.5¢  | moneyline   | 36.6¢    | 40.1¢        | 38.0¢            | kalshi     | -8.4%     | -11.7%   |
