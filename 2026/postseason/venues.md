# Shop the price: Kalshi vs Polymarket US

Pulled 2026-12-28 20:42 UTC. Each row is one team to win: the books' de-vigged consensus (fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges 0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and 0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin distribution where no book posts a moneyline.

Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five minutes before kickoff sat within 2 points of the books 84% of the time, and where the two differed by 2-5 points the books' side won about as often as the books said. The edge is small and the fee decides whether it survives, so the cheaper venue is worth checking every time.

| kickoff         | game                            | bet                       | fair   | fair_from   | kalshi   | polymarket   | polymarket_api   | best       | best_ev   | api_ev   |
|:----------------|:--------------------------------|:--------------------------|:-------|:------------|:---------|:-------------|:-----------------|:-----------|:----------|:---------|
| Dec 28 05:00 PM | Duke vs Arizona                 | Arizona to win            | 80.4¢  | moneyline   | 81.1¢    | 82.2¢        | 80.8¢            | kalshi     | -0.9%     | -0.6%    |
| Dec 28 05:00 PM | Duke vs Arizona                 | Duke to win               | 19.6¢  | moneyline   | 21.1¢    | 21.8¢        | 20.3¢            | kalshi     | -7.0%     | -3.4%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | South Carolina to win     | 82.6¢  | moneyline   | 84.0¢    | 84.5¢        | 83.3¢            | kalshi     | -1.7%     | -0.9%    |
| Dec 29 02:00 PM | East Carolina vs South Carolina | East Carolina to win      | 17.4¢  | moneyline   | 19.0¢    | 19.1¢        | 17.8¢            | kalshi     | -8.4%     | -2.1%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Clemson to win            | 57.5¢  | moneyline   | 58.7¢    | 59.7¢        | 57.5¢            | kalshi     | -2.0%     | +0.0%    |
| Dec 29 05:30 PM | Oklahoma State vs Clemson       | Oklahoma State to win     | 42.5¢  | moneyline   | 45.7¢    | 46.2¢        | 44.0¢            | kalshi     | -7.1%     | -3.5%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Oregon to win             | 62.5¢  | moneyline   | 63.6¢    | 64.6¢        | 62.5¢            | kalshi     | -1.8%     | +0.1%    |
| Dec 29 09:00 PM | Houston vs Oregon               | Houston to win            | 37.5¢  | moneyline   | 39.6¢    | 41.1¢        | 39.0¢            | kalshi     | -5.5%     | -3.9%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Louisville to win         | 22.9¢  | moneyline   | 23.2¢    | 23.4¢        | 21.9¢            | kalshi     | -1.2%     | +4.9%    |
| Dec 30 11:30 AM | Louisville vs Auburn            | Auburn to win             | 77.1¢  | moneyline   | 80.2¢    | 80.8¢        | 79.3¢            | kalshi     | -3.8%     | -2.9%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Penn State to win         | 37.4¢  | moneyline   | 36.6¢    | 37.5¢        | 35.5¢            | kalshi     | +2.3%     | +5.5%    |
| Dec 30 03:00 PM | Penn State vs Kentucky          | Kentucky to win           | 62.6¢  | moneyline   | 67.6¢    | 68.5¢        | 66.5¢            | kalshi     | -7.4%     | -5.9%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Utah to win               | 50.0¢  | moneyline   | 51.7¢    | 52.8¢        | 50.5¢            | kalshi     | -3.4%     | -1.0%    |
| Dec 30 07:30 PM | Miami vs Utah                   | Miami to win              | 50.0¢  | moneyline   | 52.8¢    | 53.8¢        | 51.5¢            | kalshi     | -5.2%     | -3.0%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Nebraska to win           | 44.0¢  | moneyline   | 45.7¢    | 46.7¢        | 44.5¢            | kalshi     | -3.8%     | -1.2%    |
| Dec 31 12:00 PM | Florida vs Nebraska             | Florida to win            | 56.0¢  | moneyline   | 58.7¢    | 59.2¢        | 57.0¢            | kalshi     | -4.6%     | -1.7%    |
| Dec 31 02:00 PM | SMU vs UCLA                     | SMU to win                | 31.9¢  | moneyline   | 28.4¢    | 29.2¢        | 27.4¢            | kalshi     | +12.4%    | +16.3%   |
| Dec 31 02:00 PM | SMU vs UCLA                     | UCLA to win               | 68.1¢  | moneyline   | 75.3¢    | 75.6¢        | 73.9¢            | kalshi     | -9.6%     | -7.8%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | USC to win                | 51.1¢  | moneyline   | 52.8¢    | 53.2¢        | 51.0¢            | kalshi     | -3.1%     | +0.2%    |
| Dec 31 03:45 PM | USC vs Ole Miss                 | Ole Miss to win           | 48.9¢  | moneyline   | 50.7¢    | 52.8¢        | 50.5¢            | kalshi     | -3.7%     | -3.3%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Missouri to win           | 58.7¢  | moneyline   | 60.7¢    | 61.7¢        | 59.5¢            | kalshi     | -3.4%     | -1.4%    |
| Dec 31 07:30 PM | Baylor vs Missouri              | Baylor to win             | 41.3¢  | moneyline   | 43.7¢    | 44.2¢        | 42.0¢            | kalshi     | -5.4%     | -1.6%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Notre Dame to win         | 77.7¢  | moneyline   | 78.2¢    | 79.9¢        | 78.4¢            | kalshi     | -0.7%     | -0.8%    |
| Jan 01 12:00 PM | Iowa vs Notre Dame              | Iowa to win               | 22.3¢  | moneyline   | 24.2¢    | 24.4¢        | 22.9¢            | kalshi     | -8.0%     | -2.4%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | Georgia to win            | 87.9¢  | moneyline   | 87.8¢    | 88.2¢        | 87.2¢            | kalshi     | +0.1%     | +0.7%    |
| Jan 01 04:00 PM | BYU vs Georgia                  | BYU to win                | 12.1¢  | moneyline   | 14.8¢    | 14.8¢        | 13.7¢            | polymarket | -17.9%    | -11.6%   |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Texas to win              | 60.4¢  | moneyline   | 62.7¢    | 64.1¢        | 62.0¢            | kalshi     | -3.7%     | -2.6%    |
| Jan 01 08:00 PM | Texas vs Wake Forest            | Wake Forest to win        | 39.6¢  | moneyline   | 41.7¢    | 41.6¢        | 39.5¢            | polymarket | -4.8%     | +0.3%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Oklahoma to win           | 57.5¢  | moneyline   | 59.7¢    | 60.7¢        | 58.5¢            | kalshi     | -3.7%     | -1.7%    |
| Jan 02 12:00 PM | Oklahoma vs Wisconsin           | Wisconsin to win          | 42.5¢  | moneyline   | 44.7¢    | 46.2¢        | 44.0¢            | kalshi     | -5.0%     | -3.5%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Louisiana Tech to win     | 23.2¢  | moneyline   | 23.2¢    | 24.4¢        | 22.9¢            | kalshi     | -0.1%     | +1.4%    |
| Jan 02 03:30 PM | Memphis vs Louisiana Tech       | Memphis to win            | 76.8¢  | moneyline   | 80.2¢    | 80.4¢        | 78.8¢            | kalshi     | -4.2%     | -2.6%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | North Dakota State to win | 77.9¢  | moneyline   | 79.2¢    | 79.0¢        | 77.4¢            | polymarket | -1.3%     | +0.7%    |
| Jan 02 04:30 PM | Ohio vs North Dakota State      | Ohio to win               | 22.1¢  | moneyline   | 24.2¢    | 25.5¢        | 23.9¢            | kalshi     | -9.0%     | -7.5%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | LSU to win                | 70.3¢  | moneyline   | 71.5¢    | 72.8¢        | 70.9¢            | kalshi     | -1.7%     | -0.9%    |
| Jan 02 07:30 PM | Iowa State vs LSU               | Iowa State to win         | 29.7¢  | moneyline   | 31.5¢    | 32.8¢        | 30.9¢            | kalshi     | -5.5%     | -3.9%    |
