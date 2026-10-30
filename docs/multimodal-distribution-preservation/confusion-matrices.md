# MPD1 六类混淆矩阵

每个部署×遮蔽先合并五折；表中行是真值，列是预测。跨部署/遮蔽汇总每方法共1,440条角色化预测，不是1,440次不同访问。

## P-ONE

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 128 | 63 | 10 | 19 | 12 | 8 |
| MDN document | 8 | 150 | 0 | 79 | 2 | 1 |
| GitHub repository | 32 | 8 | 175 | 13 | 5 | 7 |
| Wikipedia article | 4 | 80 | 0 | 148 | 8 | 0 |
| YouTube search | 4 | 0 | 1 | 3 | 161 | 71 |
| YouTube video | 5 | 0 | 2 | 0 | 71 | 162 |

## P-CONTENT

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 116 | 70 | 11 | 26 | 11 | 6 |
| MDN document | 9 | 144 | 0 | 85 | 2 | 0 |
| GitHub repository | 23 | 7 | 183 | 13 | 6 | 8 |
| Wikipedia article | 6 | 84 | 0 | 138 | 8 | 4 |
| YouTube search | 8 | 0 | 0 | 5 | 158 | 69 |
| YouTube video | 6 | 0 | 0 | 1 | 70 | 163 |

## P-EMP

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 116 | 63 | 11 | 25 | 17 | 8 |
| MDN document | 9 | 132 | 0 | 96 | 3 | 0 |
| GitHub repository | 26 | 18 | 153 | 32 | 4 | 7 |
| Wikipedia article | 3 | 76 | 5 | 137 | 15 | 4 |
| YouTube search | 12 | 1 | 0 | 1 | 152 | 74 |
| YouTube video | 4 | 0 | 2 | 1 | 84 | 149 |

## G-ONE

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 126 | 57 | 9 | 24 | 16 | 8 |
| MDN document | 9 | 148 | 0 | 80 | 2 | 1 |
| GitHub repository | 36 | 13 | 152 | 14 | 12 | 13 |
| Wikipedia article | 6 | 83 | 0 | 143 | 5 | 3 |
| YouTube search | 4 | 0 | 0 | 4 | 162 | 70 |
| YouTube video | 5 | 0 | 2 | 0 | 72 | 161 |

## G-CONTENT

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 112 | 60 | 9 | 35 | 15 | 9 |
| MDN document | 11 | 145 | 0 | 82 | 2 | 0 |
| GitHub repository | 32 | 16 | 152 | 23 | 4 | 13 |
| Wikipedia article | 6 | 86 | 0 | 138 | 6 | 4 |
| YouTube search | 8 | 0 | 1 | 4 | 150 | 77 |
| YouTube video | 5 | 0 | 0 | 1 | 74 | 160 |

## G-EMP

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 113 | 64 | 12 | 25 | 17 | 9 |
| MDN document | 9 | 133 | 0 | 95 | 3 | 0 |
| GitHub repository | 26 | 22 | 147 | 35 | 3 | 7 |
| Wikipedia article | 3 | 78 | 4 | 136 | 16 | 3 |
| YouTube search | 14 | 1 | 0 | 1 | 150 | 74 |
| YouTube video | 4 | 0 | 2 | 1 | 84 | 149 |

## Post-ONE

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 187 | 27 | 6 | 13 | 7 | 0 |
| MDN document | 7 | 197 | 0 | 34 | 0 | 2 |
| GitHub repository | 5 | 2 | 222 | 2 | 5 | 4 |
| Wikipedia article | 5 | 60 | 0 | 170 | 4 | 1 |
| YouTube search | 1 | 0 | 1 | 1 | 223 | 14 |
| YouTube video | 6 | 0 | 4 | 0 | 16 | 214 |

## Post-CONTENT

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 172 | 31 | 8 | 21 | 8 | 0 |
| MDN document | 7 | 188 | 0 | 43 | 2 | 0 |
| GitHub repository | 5 | 0 | 224 | 5 | 4 | 2 |
| Wikipedia article | 6 | 59 | 0 | 169 | 5 | 1 |
| YouTube search | 0 | 0 | 1 | 4 | 212 | 23 |
| YouTube video | 5 | 0 | 2 | 0 | 16 | 217 |

## Post-EMP

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 159 | 40 | 6 | 23 | 9 | 3 |
| MDN document | 8 | 150 | 0 | 81 | 1 | 0 |
| GitHub repository | 7 | 4 | 212 | 8 | 3 | 6 |
| Wikipedia article | 5 | 48 | 4 | 176 | 5 | 2 |
| YouTube search | 3 | 1 | 1 | 1 | 207 | 27 |
| YouTube video | 5 | 0 | 4 | 1 | 27 | 203 |

## Raw-ONE

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 129 | 65 | 11 | 14 | 12 | 9 |
| MDN document | 10 | 143 | 1 | 83 | 2 | 1 |
| GitHub repository | 40 | 15 | 153 | 17 | 2 | 13 |
| Wikipedia article | 3 | 90 | 0 | 139 | 5 | 3 |
| YouTube search | 7 | 0 | 0 | 4 | 154 | 75 |
| YouTube video | 5 | 0 | 2 | 0 | 78 | 155 |

## Raw-CONTENT

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 117 | 72 | 11 | 23 | 11 | 6 |
| MDN document | 12 | 140 | 0 | 85 | 3 | 0 |
| GitHub repository | 30 | 19 | 155 | 21 | 2 | 13 |
| Wikipedia article | 4 | 93 | 0 | 134 | 5 | 4 |
| YouTube search | 9 | 0 | 0 | 5 | 148 | 78 |
| YouTube video | 6 | 0 | 1 | 1 | 76 | 156 |

## Raw-EMP

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 116 | 65 | 11 | 24 | 16 | 8 |
| MDN document | 9 | 130 | 1 | 97 | 2 | 1 |
| GitHub repository | 26 | 21 | 150 | 33 | 3 | 7 |
| Wikipedia article | 2 | 79 | 4 | 136 | 16 | 3 |
| YouTube search | 12 | 1 | 0 | 1 | 152 | 74 |
| YouTube video | 4 | 0 | 2 | 1 | 84 | 149 |

## P-01

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 129 | 64 | 10 | 16 | 12 | 9 |
| MDN document | 9 | 143 | 0 | 85 | 2 | 1 |
| GitHub repository | 27 | 6 | 189 | 10 | 5 | 3 |
| Wikipedia article | 5 | 81 | 0 | 143 | 9 | 2 |
| YouTube search | 5 | 0 | 1 | 4 | 162 | 68 |
| YouTube video | 6 | 0 | 3 | 0 | 68 | 163 |

## P-10

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 117 | 67 | 11 | 28 | 11 | 6 |
| MDN document | 10 | 148 | 0 | 80 | 2 | 0 |
| GitHub repository | 27 | 14 | 170 | 16 | 5 | 8 |
| Wikipedia article | 5 | 82 | 0 | 144 | 7 | 2 |
| YouTube search | 8 | 0 | 0 | 5 | 154 | 73 |
| YouTube video | 5 | 0 | 0 | 1 | 70 | 164 |

## P-GAUSS

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 127 | 64 | 9 | 22 | 13 | 5 |
| MDN document | 9 | 148 | 0 | 81 | 2 | 0 |
| GitHub repository | 25 | 3 | 188 | 10 | 6 | 8 |
| Wikipedia article | 2 | 85 | 1 | 139 | 9 | 4 |
| YouTube search | 8 | 0 | 1 | 3 | 157 | 71 |
| YouTube video | 8 | 0 | 1 | 1 | 72 | 158 |

## P-RAND-20261024

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 124 | 64 | 10 | 24 | 11 | 7 |
| MDN document | 11 | 139 | 0 | 89 | 1 | 0 |
| GitHub repository | 28 | 10 | 179 | 12 | 7 | 4 |
| Wikipedia article | 1 | 81 | 1 | 146 | 8 | 3 |
| YouTube search | 4 | 0 | 2 | 4 | 159 | 71 |
| YouTube video | 3 | 0 | 1 | 1 | 77 | 158 |

## P-RAND-20261025

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 129 | 60 | 9 | 20 | 15 | 7 |
| MDN document | 14 | 140 | 0 | 84 | 2 | 0 |
| GitHub repository | 27 | 10 | 176 | 14 | 8 | 5 |
| Wikipedia article | 6 | 75 | 2 | 147 | 7 | 3 |
| YouTube search | 9 | 0 | 1 | 5 | 159 | 66 |
| YouTube video | 5 | 0 | 2 | 1 | 79 | 153 |

## P-RAND-20261026

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 125 | 65 | 7 | 23 | 12 | 8 |
| MDN document | 12 | 149 | 0 | 77 | 2 | 0 |
| GitHub repository | 28 | 6 | 179 | 13 | 5 | 9 |
| Wikipedia article | 4 | 81 | 2 | 145 | 5 | 3 |
| YouTube search | 5 | 0 | 0 | 5 | 162 | 68 |
| YouTube video | 2 | 0 | 2 | 1 | 76 | 159 |

## S

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 199 | 27 | 7 | 2 | 3 | 2 |
| MDN document | 8 | 199 | 0 | 28 | 5 | 0 |
| GitHub repository | 4 | 0 | 226 | 0 | 3 | 7 |
| Wikipedia article | 6 | 32 | 0 | 195 | 5 | 2 |
| YouTube search | 5 | 0 | 1 | 7 | 217 | 10 |
| YouTube video | 6 | 0 | 5 | 1 | 17 | 211 |

## L-P

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 201 | 26 | 4 | 3 | 4 | 2 |
| MDN document | 5 | 206 | 2 | 25 | 2 | 0 |
| GitHub repository | 4 | 2 | 222 | 1 | 5 | 6 |
| Wikipedia article | 2 | 29 | 0 | 203 | 6 | 0 |
| YouTube search | 4 | 0 | 1 | 4 | 217 | 14 |
| YouTube video | 6 | 0 | 4 | 0 | 14 | 216 |

## P-Matched-LR

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 169 | 41 | 9 | 9 | 11 | 1 |
| MDN document | 11 | 184 | 2 | 41 | 2 | 0 |
| GitHub repository | 4 | 2 | 224 | 5 | 2 | 3 |
| Wikipedia article | 5 | 67 | 0 | 159 | 8 | 1 |
| YouTube search | 6 | 0 | 2 | 4 | 190 | 38 |
| YouTube video | 7 | 0 | 2 | 1 | 34 | 196 |

## P-ONE-h0.5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 128 | 63 | 10 | 19 | 12 | 8 |
| MDN document | 8 | 150 | 0 | 79 | 2 | 1 |
| GitHub repository | 32 | 8 | 175 | 13 | 5 | 7 |
| Wikipedia article | 4 | 80 | 0 | 148 | 8 | 0 |
| YouTube search | 4 | 0 | 1 | 3 | 161 | 71 |
| YouTube video | 5 | 0 | 2 | 0 | 71 | 162 |

## P-CONTENT-h0.5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 114 | 70 | 11 | 28 | 11 | 6 |
| MDN document | 9 | 145 | 0 | 84 | 2 | 0 |
| GitHub repository | 23 | 7 | 183 | 13 | 6 | 8 |
| Wikipedia article | 6 | 84 | 0 | 138 | 8 | 4 |
| YouTube search | 8 | 0 | 0 | 5 | 158 | 69 |
| YouTube video | 6 | 0 | 0 | 1 | 69 | 164 |

## P-EMP-h0.5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 115 | 62 | 11 | 27 | 17 | 8 |
| MDN document | 9 | 132 | 1 | 95 | 3 | 0 |
| GitHub repository | 26 | 18 | 153 | 32 | 4 | 7 |
| Wikipedia article | 4 | 76 | 5 | 136 | 15 | 4 |
| YouTube search | 13 | 1 | 0 | 1 | 152 | 73 |
| YouTube video | 4 | 0 | 2 | 1 | 83 | 150 |

## Post-ONE-h0.5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 187 | 27 | 6 | 13 | 7 | 0 |
| MDN document | 7 | 197 | 0 | 34 | 0 | 2 |
| GitHub repository | 5 | 2 | 222 | 2 | 5 | 4 |
| Wikipedia article | 5 | 60 | 0 | 170 | 4 | 1 |
| YouTube search | 1 | 0 | 1 | 1 | 223 | 14 |
| YouTube video | 6 | 0 | 4 | 0 | 16 | 214 |

## Post-CONTENT-h0.5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 170 | 31 | 8 | 23 | 8 | 0 |
| MDN document | 7 | 190 | 0 | 41 | 2 | 0 |
| GitHub repository | 5 | 0 | 224 | 5 | 4 | 2 |
| Wikipedia article | 6 | 59 | 0 | 169 | 5 | 1 |
| YouTube search | 0 | 0 | 1 | 4 | 212 | 23 |
| YouTube video | 5 | 0 | 2 | 0 | 17 | 216 |

## Post-EMP-h0.5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 160 | 40 | 5 | 23 | 9 | 3 |
| MDN document | 8 | 152 | 0 | 79 | 1 | 0 |
| GitHub repository | 6 | 4 | 210 | 8 | 5 | 7 |
| Wikipedia article | 6 | 47 | 4 | 176 | 5 | 2 |
| YouTube search | 3 | 1 | 1 | 1 | 208 | 26 |
| YouTube video | 5 | 0 | 4 | 1 | 27 | 203 |

## P-ONE-h2

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 128 | 63 | 10 | 19 | 12 | 8 |
| MDN document | 8 | 150 | 0 | 79 | 2 | 1 |
| GitHub repository | 32 | 8 | 175 | 13 | 5 | 7 |
| Wikipedia article | 4 | 80 | 0 | 148 | 8 | 0 |
| YouTube search | 4 | 0 | 1 | 3 | 161 | 71 |
| YouTube video | 5 | 0 | 2 | 0 | 71 | 162 |

## P-CONTENT-h2

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 116 | 72 | 10 | 25 | 11 | 6 |
| MDN document | 9 | 142 | 0 | 87 | 2 | 0 |
| GitHub repository | 23 | 8 | 183 | 12 | 6 | 8 |
| Wikipedia article | 4 | 85 | 0 | 141 | 7 | 3 |
| YouTube search | 6 | 0 | 0 | 5 | 159 | 70 |
| YouTube video | 5 | 0 | 0 | 1 | 70 | 164 |

## P-EMP-h2

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 117 | 67 | 10 | 22 | 15 | 9 |
| MDN document | 7 | 133 | 0 | 97 | 3 | 0 |
| GitHub repository | 28 | 23 | 152 | 26 | 4 | 7 |
| Wikipedia article | 2 | 79 | 4 | 137 | 14 | 4 |
| YouTube search | 8 | 1 | 0 | 0 | 155 | 76 |
| YouTube video | 4 | 0 | 2 | 1 | 83 | 150 |

## Post-ONE-h2

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 187 | 27 | 6 | 13 | 7 | 0 |
| MDN document | 7 | 197 | 0 | 34 | 0 | 2 |
| GitHub repository | 5 | 2 | 222 | 2 | 5 | 4 |
| Wikipedia article | 5 | 60 | 0 | 170 | 4 | 1 |
| YouTube search | 1 | 0 | 1 | 1 | 223 | 14 |
| YouTube video | 6 | 0 | 4 | 0 | 16 | 214 |

## Post-CONTENT-h2

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 176 | 30 | 5 | 18 | 10 | 1 |
| MDN document | 6 | 188 | 0 | 44 | 2 | 0 |
| GitHub repository | 5 | 1 | 224 | 3 | 5 | 2 |
| Wikipedia article | 4 | 63 | 0 | 167 | 5 | 1 |
| YouTube search | 0 | 0 | 1 | 3 | 218 | 18 |
| YouTube video | 5 | 0 | 2 | 0 | 15 | 218 |

## Post-EMP-h2

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 165 | 36 | 7 | 18 | 11 | 3 |
| MDN document | 6 | 159 | 0 | 74 | 1 | 0 |
| GitHub repository | 5 | 4 | 213 | 8 | 3 | 7 |
| Wikipedia article | 3 | 57 | 3 | 169 | 7 | 1 |
| YouTube search | 0 | 1 | 1 | 0 | 213 | 25 |
| YouTube video | 5 | 0 | 4 | 0 | 26 | 205 |

