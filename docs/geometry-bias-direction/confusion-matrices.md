# GBD1 完整六类混淆矩阵

行是真值、列是预测。跨部署/遮蔽汇总每方法1,440条角色化预测，不是1,440次不同访问。

## P-ONE-M-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 128 | 63 | 10 | 19 | 12 | 8 |
| MDN document | 8 | 150 | 0 | 79 | 2 | 1 |
| GitHub repository | 32 | 8 | 175 | 13 | 5 | 7 |
| Wikipedia article | 4 | 80 | 0 | 148 | 8 | 0 |
| YouTube search | 4 | 0 | 1 | 3 | 161 | 71 |
| YouTube video | 5 | 0 | 2 | 0 | 71 | 162 |

## P-ONE-M-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 125 | 24 | 5 | 51 | 24 | 11 |
| MDN document | 21 | 146 | 0 | 68 | 3 | 2 |
| GitHub repository | 28 | 3 | 166 | 14 | 20 | 9 |
| Wikipedia article | 10 | 40 | 0 | 167 | 11 | 12 |
| YouTube search | 8 | 0 | 0 | 11 | 194 | 27 |
| YouTube video | 5 | 0 | 1 | 3 | 36 | 195 |

## P-ONE-E-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 112 | 70 | 10 | 35 | 9 | 4 |
| MDN document | 25 | 137 | 2 | 73 | 0 | 3 |
| GitHub repository | 29 | 5 | 178 | 10 | 9 | 9 |
| Wikipedia article | 8 | 62 | 2 | 148 | 13 | 7 |
| YouTube search | 7 | 0 | 11 | 12 | 143 | 67 |
| YouTube video | 7 | 0 | 7 | 4 | 53 | 169 |

## P-ONE-E-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 129 | 44 | 9 | 32 | 16 | 10 |
| MDN document | 37 | 141 | 2 | 55 | 2 | 3 |
| GitHub repository | 34 | 3 | 161 | 9 | 18 | 15 |
| Wikipedia article | 10 | 39 | 0 | 162 | 17 | 12 |
| YouTube search | 10 | 0 | 6 | 7 | 164 | 53 |
| YouTube video | 10 | 0 | 7 | 3 | 39 | 181 |

## P-CONTENT-M-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 116 | 70 | 11 | 26 | 11 | 6 |
| MDN document | 9 | 144 | 0 | 85 | 2 | 0 |
| GitHub repository | 23 | 7 | 183 | 13 | 6 | 8 |
| Wikipedia article | 6 | 84 | 0 | 138 | 8 | 4 |
| YouTube search | 8 | 0 | 0 | 5 | 158 | 69 |
| YouTube video | 6 | 0 | 0 | 1 | 70 | 163 |

## P-CONTENT-M-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 117 | 34 | 4 | 64 | 14 | 7 |
| MDN document | 24 | 146 | 3 | 66 | 1 | 0 |
| GitHub repository | 25 | 5 | 169 | 21 | 15 | 5 |
| Wikipedia article | 9 | 45 | 3 | 166 | 9 | 8 |
| YouTube search | 13 | 0 | 1 | 17 | 183 | 26 |
| YouTube video | 2 | 1 | 4 | 7 | 44 | 182 |

## P-CONTENT-E-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 102 | 74 | 8 | 38 | 14 | 4 |
| MDN document | 18 | 132 | 1 | 85 | 3 | 1 |
| GitHub repository | 25 | 8 | 177 | 13 | 7 | 10 |
| Wikipedia article | 5 | 83 | 2 | 126 | 15 | 9 |
| YouTube search | 20 | 0 | 1 | 15 | 149 | 55 |
| YouTube video | 10 | 0 | 3 | 5 | 66 | 156 |

## P-CONTENT-E-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 130 | 45 | 11 | 33 | 16 | 5 |
| MDN document | 44 | 131 | 0 | 62 | 2 | 1 |
| GitHub repository | 35 | 3 | 162 | 17 | 10 | 13 |
| Wikipedia article | 13 | 50 | 4 | 145 | 14 | 14 |
| YouTube search | 14 | 1 | 2 | 11 | 172 | 40 |
| YouTube video | 8 | 0 | 4 | 9 | 31 | 188 |

## G-ONE-M-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 126 | 57 | 9 | 24 | 16 | 8 |
| MDN document | 9 | 148 | 0 | 80 | 2 | 1 |
| GitHub repository | 36 | 13 | 152 | 14 | 12 | 13 |
| Wikipedia article | 6 | 83 | 0 | 143 | 5 | 3 |
| YouTube search | 4 | 0 | 0 | 4 | 162 | 70 |
| YouTube video | 5 | 0 | 2 | 0 | 72 | 161 |

## G-ONE-M-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 102 | 28 | 0 | 61 | 31 | 18 |
| MDN document | 14 | 148 | 0 | 72 | 6 | 0 |
| GitHub repository | 22 | 8 | 112 | 27 | 57 | 14 |
| Wikipedia article | 14 | 54 | 0 | 145 | 21 | 6 |
| YouTube search | 6 | 0 | 0 | 20 | 169 | 45 |
| YouTube video | 13 | 2 | 0 | 6 | 44 | 175 |

## G-ONE-E-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 108 | 64 | 12 | 35 | 18 | 3 |
| MDN document | 27 | 145 | 1 | 64 | 0 | 3 |
| GitHub repository | 35 | 9 | 143 | 12 | 26 | 15 |
| Wikipedia article | 10 | 76 | 2 | 129 | 13 | 10 |
| YouTube search | 7 | 0 | 7 | 15 | 145 | 66 |
| YouTube video | 8 | 1 | 6 | 5 | 72 | 148 |

## G-ONE-E-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 104 | 47 | 5 | 44 | 26 | 14 |
| MDN document | 36 | 140 | 0 | 57 | 4 | 3 |
| GitHub repository | 30 | 6 | 111 | 25 | 56 | 12 |
| Wikipedia article | 14 | 59 | 1 | 138 | 25 | 3 |
| YouTube search | 9 | 1 | 6 | 20 | 152 | 52 |
| YouTube video | 10 | 3 | 5 | 10 | 58 | 154 |

## G-CONTENT-M-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 112 | 60 | 9 | 35 | 15 | 9 |
| MDN document | 11 | 145 | 0 | 82 | 2 | 0 |
| GitHub repository | 32 | 16 | 152 | 23 | 4 | 13 |
| Wikipedia article | 6 | 86 | 0 | 138 | 6 | 4 |
| YouTube search | 8 | 0 | 1 | 4 | 150 | 77 |
| YouTube video | 5 | 0 | 0 | 1 | 74 | 160 |

## G-CONTENT-M-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 100 | 25 | 5 | 70 | 21 | 19 |
| MDN document | 23 | 126 | 2 | 83 | 4 | 2 |
| GitHub repository | 30 | 10 | 134 | 31 | 19 | 16 |
| Wikipedia article | 11 | 53 | 3 | 150 | 13 | 10 |
| YouTube search | 12 | 0 | 11 | 16 | 161 | 40 |
| YouTube video | 9 | 1 | 1 | 13 | 58 | 158 |

## G-CONTENT-E-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 95 | 71 | 9 | 41 | 20 | 4 |
| MDN document | 18 | 146 | 0 | 72 | 3 | 1 |
| GitHub repository | 30 | 15 | 150 | 11 | 17 | 17 |
| Wikipedia article | 8 | 91 | 2 | 112 | 14 | 13 |
| YouTube search | 15 | 0 | 0 | 16 | 147 | 62 |
| YouTube video | 9 | 0 | 3 | 5 | 75 | 148 |

## G-CONTENT-E-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 116 | 37 | 14 | 44 | 19 | 10 |
| MDN document | 37 | 135 | 1 | 59 | 6 | 2 |
| GitHub repository | 28 | 7 | 117 | 27 | 38 | 23 |
| Wikipedia article | 13 | 67 | 3 | 133 | 15 | 9 |
| YouTube search | 17 | 0 | 5 | 12 | 152 | 54 |
| YouTube video | 11 | 1 | 3 | 13 | 58 | 154 |

## Post-ONE-M-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 187 | 27 | 6 | 13 | 7 | 0 |
| MDN document | 7 | 197 | 0 | 34 | 0 | 2 |
| GitHub repository | 5 | 2 | 222 | 2 | 5 | 4 |
| Wikipedia article | 5 | 60 | 0 | 170 | 4 | 1 |
| YouTube search | 1 | 0 | 1 | 1 | 223 | 14 |
| YouTube video | 6 | 0 | 4 | 0 | 16 | 214 |

## Post-ONE-M-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 201 | 16 | 5 | 8 | 8 | 2 |
| MDN document | 12 | 180 | 0 | 46 | 1 | 1 |
| GitHub repository | 8 | 3 | 215 | 3 | 7 | 4 |
| Wikipedia article | 8 | 44 | 0 | 181 | 4 | 3 |
| YouTube search | 3 | 0 | 1 | 6 | 217 | 13 |
| YouTube video | 8 | 0 | 3 | 1 | 20 | 208 |

## Post-ONE-E-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 146 | 38 | 8 | 38 | 6 | 4 |
| MDN document | 17 | 180 | 1 | 39 | 0 | 3 |
| GitHub repository | 10 | 1 | 206 | 7 | 10 | 6 |
| Wikipedia article | 6 | 46 | 2 | 168 | 12 | 6 |
| YouTube search | 4 | 0 | 12 | 7 | 174 | 43 |
| YouTube video | 6 | 0 | 11 | 4 | 29 | 190 |

## Post-ONE-E-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 169 | 29 | 6 | 25 | 5 | 6 |
| MDN document | 34 | 172 | 0 | 30 | 1 | 3 |
| GitHub repository | 24 | 5 | 181 | 7 | 13 | 10 |
| Wikipedia article | 7 | 48 | 2 | 167 | 12 | 4 |
| YouTube search | 6 | 0 | 9 | 10 | 181 | 34 |
| YouTube video | 8 | 0 | 9 | 2 | 37 | 184 |

## Post-CONTENT-M-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 172 | 31 | 8 | 21 | 8 | 0 |
| MDN document | 7 | 188 | 0 | 43 | 2 | 0 |
| GitHub repository | 5 | 0 | 224 | 5 | 4 | 2 |
| Wikipedia article | 6 | 59 | 0 | 169 | 5 | 1 |
| YouTube search | 0 | 0 | 1 | 4 | 212 | 23 |
| YouTube video | 5 | 0 | 2 | 0 | 16 | 217 |

## Post-CONTENT-M-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 180 | 26 | 7 | 18 | 8 | 1 |
| MDN document | 13 | 174 | 0 | 50 | 2 | 1 |
| GitHub repository | 8 | 1 | 220 | 4 | 4 | 3 |
| Wikipedia article | 12 | 46 | 0 | 174 | 4 | 4 |
| YouTube search | 1 | 0 | 2 | 7 | 210 | 20 |
| YouTube video | 5 | 0 | 4 | 0 | 18 | 213 |

## Post-CONTENT-E-F

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 140 | 46 | 4 | 38 | 10 | 2 |
| MDN document | 12 | 183 | 0 | 42 | 2 | 1 |
| GitHub repository | 8 | 2 | 211 | 6 | 8 | 5 |
| Wikipedia article | 2 | 65 | 2 | 151 | 12 | 8 |
| YouTube search | 2 | 0 | 3 | 9 | 197 | 29 |
| YouTube video | 7 | 0 | 8 | 3 | 28 | 194 |

## Post-CONTENT-E-B5

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 164 | 32 | 7 | 23 | 9 | 5 |
| MDN document | 29 | 167 | 1 | 40 | 2 | 1 |
| GitHub repository | 19 | 8 | 184 | 4 | 12 | 13 |
| Wikipedia article | 8 | 51 | 2 | 153 | 15 | 11 |
| YouTube search | 6 | 0 | 3 | 6 | 191 | 34 |
| YouTube video | 12 | 0 | 7 | 1 | 25 | 195 |

## P-ONE-M-B1

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 114 | 26 | 5 | 65 | 17 | 13 |
| MDN document | 7 | 141 | 1 | 89 | 1 | 1 |
| GitHub repository | 10 | 1 | 196 | 17 | 12 | 4 |
| Wikipedia article | 4 | 35 | 1 | 190 | 7 | 3 |
| YouTube search | 2 | 0 | 3 | 11 | 166 | 58 |
| YouTube video | 3 | 0 | 3 | 3 | 25 | 206 |

## P-ONE-M-SB6

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 132 | 57 | 11 | 21 | 12 | 7 |
| MDN document | 11 | 162 | 2 | 65 | 0 | 0 |
| GitHub repository | 28 | 12 | 171 | 7 | 6 | 16 |
| Wikipedia article | 5 | 83 | 0 | 142 | 8 | 2 |
| YouTube search | 4 | 0 | 0 | 2 | 167 | 67 |
| YouTube video | 5 | 0 | 2 | 0 | 65 | 168 |

## P-ONE-E-SB6

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 125 | 58 | 16 | 26 | 9 | 6 |
| MDN document | 33 | 140 | 3 | 61 | 1 | 2 |
| GitHub repository | 33 | 3 | 165 | 10 | 8 | 21 |
| Wikipedia article | 6 | 61 | 2 | 147 | 14 | 10 |
| YouTube search | 8 | 0 | 7 | 5 | 147 | 73 |
| YouTube video | 10 | 0 | 7 | 2 | 54 | 167 |

## P-FULL-LR

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 169 | 41 | 9 | 9 | 11 | 1 |
| MDN document | 11 | 184 | 2 | 41 | 2 | 0 |
| GitHub repository | 4 | 2 | 224 | 5 | 2 | 3 |
| Wikipedia article | 5 | 67 | 0 | 159 | 8 | 1 |
| YouTube search | 6 | 0 | 2 | 4 | 190 | 38 |
| YouTube video | 7 | 0 | 2 | 1 | 34 | 196 |

## G-FULL-LR

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 145 | 25 | 12 | 22 | 25 | 11 |
| MDN document | 8 | 181 | 2 | 49 | 0 | 0 |
| GitHub repository | 14 | 4 | 187 | 14 | 17 | 4 |
| Wikipedia article | 17 | 64 | 9 | 147 | 1 | 2 |
| YouTube search | 7 | 0 | 15 | 0 | 166 | 52 |
| YouTube video | 8 | 0 | 3 | 0 | 59 | 170 |

## Post-FULL-LR

| truth | Bing search | MDN document | GitHub repository | Wikipedia article | YouTube search | YouTube video |
| --- | --- | --- | --- | --- | --- | --- |
| Bing search | 187 | 34 | 6 | 5 | 6 | 2 |
| MDN document | 9 | 189 | 0 | 39 | 2 | 1 |
| GitHub repository | 3 | 1 | 226 | 3 | 3 | 4 |
| Wikipedia article | 5 | 41 | 0 | 182 | 11 | 1 |
| YouTube search | 7 | 0 | 0 | 3 | 223 | 7 |
| YouTube video | 8 | 0 | 4 | 0 | 20 | 208 |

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

