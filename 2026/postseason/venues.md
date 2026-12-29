# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-29 13:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                                | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:------------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 29 02:00 PM | East Carolina vs South Carolina     | East Carolina to win      | 17.4¢  | moneyline   | 16.9¢    | 16.9¢        | 15.8¢            | kalshi     | +2.9%     | +10.5%   |
| Dec 29 02:00 PM | East Carolina vs South Carolina     | South Carolina to win     | 82.6¢  | moneyline   | 85.9¢    | 86.4¢        | 85.3¢            | kalshi     | -3.9%     | -3.2%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson           | Clemson to win            | 58.7¢  | moneyline   | 60.7¢    | 61.7¢        | 59.5¢            | kalshi     | -3.4%     | -1.4%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson           | Oklahoma State to win     | 41.3¢  | moneyline   | 43.7¢    | 44.2¢        | 42.0¢            | kalshi     | -5.4%     | -1.6%    |
| Dec 29 09:00 PM | Houston vs Oregon                   | Houston to win            | 36.4¢  | moneyline   | 37.6¢    | 38.5¢        | 36.5¢            | kalshi     | -3.3%     | -0.3%    |
| Dec 29 09:00 PM | Houston vs Oregon                   | Oregon to win             | 63.6¢  | moneyline   | 66.6¢    | 67.0¢        | 65.0¢            | kalshi     | -4.4%     | -2.1%    |
| Dec 30 11:30 AM | Louisville vs Auburn                | Auburn to win             | 78.8¢  | moneyline   | 81.1¢    | 81.8¢        | 80.3¢            | kalshi     | -2.8%     | -1.8%    |
| Dec 30 11:30 AM | Louisville vs Auburn                | Louisville to win         | 21.1¢  | moneyline   | 22.2¢    | 22.3¢        | 20.8¢            | kalshi     | -4.6%     | +1.5%    |
| Dec 30 03:00 PM | Penn State vs Kentucky              | Penn State to win         | 37.4¢  | moneyline   | 37.6¢    | 38.0¢        | 36.0¢            | kalshi     | -0.5%     | +4.0%    |
| Dec 30 03:00 PM | Penn State vs Kentucky              | Kentucky to win           | 62.6¢  | moneyline   | 66.6¢    | 67.5¢        | 65.5¢            | kalshi     | -6.0%     | -4.4%    |
| Dec 30 07:30 PM | Miami vs Utah                       | Utah to win               | 50.0¢  | moneyline   | 51.7¢    | 52.8¢        | 50.5¢            | kalshi     | -3.4%     | -1.0%    |
| Dec 30 07:30 PM | Miami vs Utah                       | Miami to win              | 50.0¢  | moneyline   | 52.8¢    | 53.2¢        | 51.0¢            | kalshi     | -5.2%     | -2.0%    |
| Dec 31 12:00 PM | Florida vs Nebraska                 | Florida to win            | 55.4¢  | moneyline   | 57.7¢    | 58.2¢        | 56.0¢            | kalshi     | -4.0%     | -1.1%    |
| Dec 31 12:00 PM | Florida vs Nebraska                 | Nebraska to win           | 44.6¢  | moneyline   | 46.7¢    | 47.7¢        | 45.5¢            | kalshi     | -4.6%     | -2.0%    |
| Dec 31 02:00 PM | SMU vs UCLA                         | SMU to win                | 31.4¢  | moneyline   | 28.4¢    | 28.6¢        | 26.9¢            | kalshi     | +10.5%    | +16.5%   |
| Dec 31 02:00 PM | SMU vs UCLA                         | UCLA to win               | 68.6¢  | moneyline   | 75.3¢    | 76.1¢        | 74.4¢            | kalshi     | -8.9%     | -7.7%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | USC to win                | 47.5¢  | moneyline   | 47.7¢    | 48.2¢        | 46.0¢            | kalshi     | -0.4%     | +3.3%    |
| Dec 31 03:45 PM | USC vs Ole Miss                     | Ole Miss to win           | 52.5¢  | moneyline   | 56.7¢    | 57.7¢        | 55.5¢            | kalshi     | -7.5%     | -5.5%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Missouri to win           | 58.7¢  | moneyline   | 60.7¢    | 61.7¢        | 59.5¢            | kalshi     | -3.4%     | -1.4%    |
| Dec 31 07:30 PM | Baylor vs Missouri                  | Baylor to win             | 41.3¢  | moneyline   | 43.7¢    | 44.2¢        | 42.0¢            | kalshi     | -5.4%     | -1.6%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Notre Dame to win         | 77.7¢  | moneyline   | 79.2¢    | 79.9¢        | 78.4¢            | kalshi     | -1.9%     | -0.8%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame                  | Iowa to win               | 22.3¢  | moneyline   | 24.2¢    | 24.4¢        | 22.9¢            | kalshi     | -8.0%     | -2.4%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | Georgia to win            | 87.9¢  | moneyline   | 87.8¢    | 88.2¢        | 87.2¢            | kalshi     | +0.1%     | +0.7%    |
| Jan 01 04:00 PM | BYU vs Georgia                      | BYU to win                | 12.1¢  | moneyline   | 14.8¢    | 14.8¢        | 13.7¢            | polymarket | -17.9%    | -11.6%   |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Texas to win              | 61.4¢  | moneyline   | 62.7¢    | 63.6¢        | 61.5¢            | kalshi     | -2.0%     | -0.1%    |
| Jan 01 08:00 PM | Texas vs Wake Forest                | Wake Forest to win        | 38.6¢  | moneyline   | 41.7¢    | 42.1¢        | 40.0¢            | kalshi     | -7.4%     | -3.5%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Oklahoma to win           | 57.5¢  | moneyline   | 58.7¢    | 60.7¢        | 58.5¢            | kalshi     | -2.0%     | -1.7%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin               | Wisconsin to win          | 42.5¢  | moneyline   | 44.7¢    | 45.7¢        | 43.5¢            | kalshi     | -5.0%     | -2.4%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Louisiana Tech to win     | 23.2¢  | moneyline   | 23.2¢    | 23.9¢        | 22.4¢            | kalshi     | -0.1%     | +3.7%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech           | Memphis to win            | 76.8¢  | moneyline   | 80.2¢    | 80.4¢        | 78.8¢            | kalshi     | -4.2%     | -2.6%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | North Dakota State to win | 77.9¢  | moneyline   | 79.2¢    | 80.4¢        | 78.8¢            | kalshi     | -1.6%     | -1.2%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State          | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 24.4¢        | 22.9¢            | kalshi     | -9.0%     | -3.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | LSU to win                | 70.3¢  | moneyline   | 71.5¢    | 72.3¢        | 70.4¢            | kalshi     | -1.7%     | -0.3%    |
| Jan 02 07:30 PM | Iowa State vs LSU                   | Iowa State to win         | 29.7¢  | moneyline   | 31.5¢    | 32.8¢        | 30.9¢            | kalshi     | -5.5%     | -3.9%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | South Dakota State to win | 52.4¢  | moneyline   |          | 54.8¢        | 52.5¢            | polymarket | -4.2%     | -0.1%    |
| Jan 11 07:30 PM | South Dakota State vs Montana State | Montana State to win      | 47.5¢  | moneyline   |          | 52.2¢        | 50.0¢            | polymarket | -9.0%     | -4.9%    |
