# NHI_analysis

野村ホールディングス（NHI）のfinancial statementsを、**companyがnode、moneyのflowがedge**のgraphとして、年次で整理したrepositoryです。

- period：2022年3月期〜2026年3月期（FY2026 = 2026年3月期）
- unit：graphとtableは **JPY bn（十億円）**、`data/statements.csv` は **JPY mn（百万円）**
- NHI連結はUS基準、NHI単体・NSC（野村證券）・NAM（野村アセットマネジメント）はJapan基準です。基準がdifferentなので、連結とのcompareはroughです。

## Graphの見方

| edge | meaning |
|---|---|
| orange | group内部のflow。連結ではremoveされる |
| purple | groupまたはNHI単体から見たoutsideとのflow |
| grayのdashed | loanの期末残高（flowではなくstock） |

- edgeのwidthは、amountがlargeなほどthickです。panel Aとpanel Bではscaleがdifferentです。
- `Affiliates total` は関係会社全部のtotalで、NSCとNAMもincludeします。

## Graph（年次）

### FY2026（2026年3月期）
![FY2026](figures/flow_FY2026.png)

### FY2025（2025年3月期）
![FY2025](figures/flow_FY2025.png)

### FY2024（2024年3月期）
![FY2024](figures/flow_FY2024.png)

### FY2023（2023年3月期）
![FY2023](figures/flow_FY2023.png)

### FY2022（2022年3月期）
![FY2022](figures/flow_FY2022.png)

## Edgeのtable（panel B）

<!-- EDGES -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| NSC → NHI：dividend | 85.0 | 67.5 | 83.6 | 104.3 | 121.5 |
| NAM → NHI：dividend | 26.3 | 24.9 | 55.8 | 28.2 | 38.1 |
| Other affiliates → NHI：dividend | 16.2 | 58.3 | 19.2 | 42.9 | 40.0 |
| NAM → NSC：fund sales fee | 29.1 | 27.2 | 30.3 | 40.3 | 48.2 |
| NHI → NAM：loan (year-end balance) | 0.0 | 0.0 | 13.7 | 6.0 | 32.1 |
| Affiliates total → NHI：loan interest | 52.7 | 134.7 | 239.7 | 274.8 | 270.8 |
| Affiliates total → NHI：asset usage, rent, trademark, other | 175.2 | 186.9 | 209.1 | 215.4 | 234.0 |
| NHI → Lenders：interest expense | 51.4 | 148.9 | 267.5 | 306.0 | 305.1 |
| NHI → Other cost：other operating expense | 196.4 | 209.9 | 212.8 | 232.6 | 239.9 |
| NHI → Shareholders：dividend | 70.7 | 57.3 | 60.2 | 112.5 | 179.7 |
| NHI → Shareholders：share buyback | 39.6 | 24.7 | 61.0 | 59.0 | 101.5 |
<!-- /EDGES -->

## Statementsのtable

### NHI連結
<!-- CONS -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| total revenue | 1,594.0 | 2,486.7 | 4,157.3 | 4,736.7 | 4,758.5 |
| net revenue | 1,363.9 | 1,335.6 | 1,562.0 | 1,892.5 | 2,167.7 |
| pretax profit | 226.6 | 149.5 | 273.9 | 472.0 | 539.8 |
| net income | 143.0 | 92.8 | 165.9 | 340.7 | 362.1 |
| total equity | 2,972.8 | 3,224.1 | 3,448.5 | 3,581.0 | 3,854.9 |
| total assets | 43,412.2 | 47,771.8 | 55,147.2 | 56,802.2 | 62,645.9 |
| operating cf | -862.8 | -694.8 | 132.6 | -678.6 | -843.0 |
| investing cf | -593.2 | -233.2 | -887.9 | -848.6 | -1,498.9 |
| financing cf | 1,112.7 | 1,283.9 | 1,012.9 | 1,679.7 | 2,095.9 |
<!-- /CONS -->

### NHI単体
<!-- PARENT -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| operating revenue | 355.5 | 472.3 | 557.3 | 665.6 | 704.5 |
| asset usage fee | 102.3 | 108.7 | 110.9 | 110.5 | 123.9 |
| rent income | 28.3 | 28.7 | 27.8 | 27.6 | 26.7 |
| trademark fee | 38.5 | 34.2 | 45.9 | 53.5 | 61.0 |
| dividend from affiliates | 127.5 | 150.7 | 108.6 | 175.4 | 199.6 |
| loan interest from affiliates | 52.7 | 134.7 | 239.7 | 274.8 | 270.8 |
| other revenue | 6.2 | 15.4 | 24.5 | 23.8 | 22.5 |
| operating expense | 247.8 | 358.8 | 480.4 | 538.6 | 544.9 |
| interest expense | 51.4 | 148.9 | 267.5 | 306.0 | 305.1 |
| ordinary profit | 114.6 | 122.0 | 83.7 | 140.7 | 161.4 |
| extraordinary gain | 109.7 | 82.1 | 20.2 | 1.7 | 3.6 |
| extraordinary loss | 13.4 | 8.3 | 5.0 | 5.0 | 25.4 |
| income tax | 34.5 | 21.5 | 8.3 | 4.7 | 6.5 |
| net income | 176.5 | 174.3 | 90.5 | 132.7 | 133.0 |
| shares of affiliates | 2,531.6 | 2,523.7 | 2,497.1 | 2,493.8 | 2,591.8 |
| net assets | 2,546.2 | 2,578.1 | 2,540.9 | 2,576.0 | 2,482.3 |
| total assets | 8,985.2 | 9,514.7 | 10,626.8 | 11,082.4 | 11,992.2 |
| dividend paid | 70.7 | 57.3 | 60.2 | 112.5 | 179.7 |
| share buyback | 39.6 | 24.7 | 61.0 | 59.0 | 101.5 |
<!-- /PARENT -->

### NSC（単体）
<!-- NSC -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| net revenue | 514.3 | 488.8 | 628.6 | 723.8 | 805.7 |
| ordinary profit | 74.8 | 44.3 | 148.8 | 214.5 | 242.5 |
| pretax profit | n/a | n/a | 150.5 | 207.3 | 235.7 |
| net income | 67.5 | 33.6 | 104.3 | 146.5 | 162.4 |
| net assets | n/a | 585.3 | 603.1 | 646.4 | 687.3 |
| total assets | n/a | n/a | 17,078.9 | 15,605.7 | 16,784.4 |
| dividend paid | 85.0 | 67.5 | 83.6 | 104.3 | 121.5 |
| dividend paid from capital surplus | n/a | n/a | 50.0 | 0.0 | n/a |
<!-- /NSC -->

### NAM（単体）
<!-- NAM -->
| JPY bn | 2022/3 | 2023/3 | 2024/3 | 2025/3 | 2026/3 |
|---|---:|---:|---:|---:|---:|
| revenue | 133.9 | 132.0 | 146.2 | 179.8 | 206.7 |
| pretax profit | 35.5 | 35.4 | 38.7 | 53.1 | 60.2 |
| net income | 24.9 | 26.1 | 28.2 | 38.1 | 45.4 |
| net assets | 86.4 | 87.6 | 60.1 | 70.1 | 77.5 |
| total assets | 124.4 | 124.7 | 116.6 | 123.8 | 162.6 |
| dividend paid | 26.3 | 24.9 | 55.8 | 28.2 | 38.1 |
| fee paid to NSC | 29.1 | 27.2 | 30.3 | 40.3 | 48.2 |
| borrowing from NHI year end | 0.0 | 0.0 | 13.7 | 6.0 | 32.1 |
<!-- /NAM -->

## Calculationしたnumberとassumption

discloseされたnumberではなく、このrepositoryでcalculateしたものです。`data/edges.csv` の `type` が `derived` のrowです。

- **Other affiliatesのdividend** = NHI単体の関係会社受取配当金 − NSCのdividend − NAMのdividend
  - FY2024のNSCのdividend 83.6のうち50.0は、資本剰余金からのdividendです。receiveする側では、通常、受取配当金ではなく株式の帳簿価額のdecreaseになるため、このsubtractionからexcludeしました。
- **NSCのFY2026のdividend 121.5**：FY2026のstatementsのdividendのrowは直接readできていません。2025年4月25日に決議された期末配当 121,511 mnをuseしました。`期首net assets 646,374 + net income 162,409 − 121,511 = 期末net assets 687,272` がexactにmatchします。
- **Cost**（panel A）= net revenue − pre-tax profit
- **Tax・NCI**（panel A）= pre-tax profit − 当社株主に帰属するnet income（NCI = 非支配持分）
- **Other cost**（panel B）= 営業費用 − 金融費用。いずれも、payeeに関係会社がincludeされます。
- `usage fee etc.` = 資産利用料 + 不動産賃貸収入 + 商標使用料 + その他。関係会社以外からのsmallなamountもincludeします。
- NHI単体の営業外損益・特別損益・taxは、graphにはdrawせず、tableだけにあります。そのため、NHI単体のnodeのinとoutの差は、net incomeとmatchしません。
- `n/a` は、sourceからconfirmできなかったnumberです。

## Sources

すべてcompanyまたは公的機関のpublic documentです（access：2026年12月26日）。IDは `data/statements.csv` の `source` columnに対応します。

| ID | document | use |
|---|---|---|
| S1 | [野村ホールディングス 第122期 有価証券報告書（EDINET S100YC5C）](https://disclosure2dl.edinet-fsa.go.jp/searchdocument/pdf/S100YC5C.pdf) | NHI連結（5年分）、NHI単体（FY2025・FY2026、主要指標は5年分）、NSCのFY2026 |
| S2 | [野村ホールディングス 第119期 有価証券報告書](https://www.nomuraholdings.com/jp/investor/library/report/main/04/teaserItems5/0/linkList/0/link/119_full_jsec.pdf) | NHI単体（FY2022・FY2023） |
| S3 | [野村ホールディングス 第120期 有価証券報告書（EDINET S100TTEY、gBizINFO）](https://info.gbiz.go.jp/hojin/edinetDownload?docId=S100TTEY) | NHI単体（FY2024） |
| S4 | 野村證券 業務及び財産の状況に関する説明書 [2022年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/01/multiFileUpload20/link/disclosure_2022.pdf)・[2023年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/00/multiFileUpload20/link/disclosure_2023.pdf) ※ | NSC（FY2022・FY2023） |
| S5 | [野村證券 業務及び財産の状況に関する説明書 2025年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/014/multiFileUpload20/link/disclosure_2025.pdf) | NSC（FY2024・FY2025、FY2023の一部） |
| S6 | [野村證券 業務及び財産の状況に関する説明書 2026年3月期](https://www.nomuraholdings.com/jp/company/group/nsc/nsc/main/0111/teaserItems1/0/tableContents/013/multiFileUpload20/link/disclosure_2025.pdf) ※ | NSC（FY2026） |
| S7 | S5に記載の2025年4月25日の決議と、S1・S5のnet assetsからのcheck | NSCのFY2026のdividend |
| S8 | [野村アセットマネジメント 財務状況等 2022年3月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202203.pdf) | NAM（FY2022） |
| S9 | [野村アセットマネジメント 財務状況等 2024年3月期](https://www.nomura-am.co.jp/corporate/zaimu/pdf/c_202403.pdf) | NAM（FY2023・FY2024） |
| S10 | [野村アセットマネジメント 財務状況等 2026年3月期](https://nomura-am.co.jp/corporate/zaimu/pdf/c_202603.pdf) | NAM（FY2025・FY2026） |

※ PDF全体はopenできず、search resultに表示されたPDFの抜粋からnumberをreadしました。ほかのnumberも、PDFのtextから自動でextractしたものです。importantなuseのbeforeに、原本とcompareしてください。

## Build

```bash
pip install matplotlib
python scripts/build.py
```

`data/statements.csv` をeditしてrunすると、graph、`data/edges.csv`、このREADMEのtableがupdateされます。NHI単体の営業収益の内訳とnet income、NSC・NAMのnet assetsのroll-forwardは、run時に自動でcheckします。
