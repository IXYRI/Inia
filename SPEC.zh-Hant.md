# Inia 1.0

本文件是繁體中文版。`SPEC.md` 與 `SPEC.ja.md` 是同一規範的平行版本，具同等效力，不指定任何一版具有優先權。

## 1. 從一筆設定讀起

~~~ini
@serif = { family = "Source Han Serif", size = 14 }

[ui] = modern
font = default { += @serif, size = 16 }
tags = [cjk, serif]

[ui]
tags += [opentype]
~~~

上例求值後：

- `ui` 是一張帶主值 `"modern"` 的有序表，下轄 `font` 與 `tags` 兩鍵。
- `ui / font` 混入模板 `@serif` 並覆寫 `size`，成為帶主值 `"default"`、下轄 `family = "Source Han Serif"` 與 `size = "16"` 的有序表。
- `ui / tags` 追加元素後成為列表 `["cjk", "serif", "opentype"]`。
- 模板 `@serif` 僅存於全局模板表，不進入輸出結果。

Inia 文件使用 `.ini` 副檔名與 `;` 註釋，由上而下單遍求值，無檔案引入、無字串插值、無延後求值，亦不以相容 Windows profile API 為目標。將基礎設定、`[]` 與用戶補丁依序串接，即可確定性地完成覆寫、增刪與插隊。

## 2. 數據模型

### 2.1 節點

一棵 Inia 數據樹由節點（`Node`）構成。每個節點皆為二元組 `(value, children)`：

- `value`（主值）：`null` 或 UTF-8 字串（含空字串 `""`）。
- `children`（子容器）：互斥的三態之一：
  1. `None`：無子容器。有效節點必滿足不變量：`children` 為 `None` 時，`value` 必不為 `null`（即不存在 `(null, None)`）。
  2. `Map`：保留插入順序的有序表 `OrderedMap<String, Node>`，可為空表。鍵為正規化後的字串 `K`。
  3. `List`：保留元素順序的列表 `List<Node>`，可為空列表。

Inia 的一切標量值皆為 UTF-8 字串，不內建布林、數值、日期或空值標量類型；字串如何解釋由宿主程式決定。

### 2.2 節點深度相等

兩個節點 `A` 與 `B` 深度相等（記作 `A == B`），當且僅當：

1. `A.value` 與 `B.value` 同為 `null`，或為碼位序列完全相同的字串；且
2. `A.children` 與 `B.children` 種類相同：
   - 同為 `None`；或
   - 同為長度相等的 `List`，且對每個位置 `0 <= i < n` 皆有 `A.list[i] == B.list[i]`；或
   - 同為項數相等的 `Map`，且對每個序位 `0 <= i < n`，兩者在該序位的鍵碼位序列相同且對應子節點深度相等（鍵序不同即不相等）。

### 2.3 單遍求值狀態

解析器維護四項求值狀態，自文件開頭至末尾單遍執行：

- `root`：數據樹根節點，初始為 `(value = null, children = Map([]))`。`root.value` 恆為 `null`。
- `templates`：全局模板表，初始為 `(value = null, children = Map([]))`，與 `root` 隔離，不進入最終輸出。
- `current_map`：當前作用中的 `Map` 節點，初始指向 `root`。
- `cursor`：新鍵插入 `current_map` 時的游標位置，取值為 `Append`（追加於表尾，初始值）或 `Index(i)`（插入於以 `0` 為起點的序位 `i`，滿足 `0 <= i <= len(current_map)`）。

## 3. 文本與詞法

### 3.1 編碼、換行與空白

- 輸入必須是合法的 UTF-8 位元組序列；非法 UTF-8 報 `E-SYNTAX`。
- 輸入開頭若存在一個 UTF-8 BOM（`U+FEFF`），予以忽略。
- 詞法掃描前，將所有 `CRLF`（`U+000D U+000A`）與單獨的 `CR`（`U+000D`）正規化為 `LF`（`U+000A`）。
- **空白**（`WSP`）僅指 ASCII 空格 `SP`（`U+0020`）與水平定位字元 `HTAB`（`U+0009`）。全角空格（`U+3000`）等其它 Unicode 空白字元皆為普通正文。

### 3.2 註釋

- 略去行首 `0*WSP` 後以 `;`（`U+003B`）開頭的整行是註釋行。
- 在單行引號字串與 `|` 多行文本塊內容之外，前面緊鄰至少一個 `WSP` 的 `;`（即 `1*WSP ";"`）開啟行尾註釋，直至該行 `LF` 或文件結束（EOF）。
- 前面未緊鄰 `WSP` 的 `;`（如 `a;b`、`https://example.com/a;v=1`）是普通字面字元。`#` 恆為普通字元，不是註釋符。

### 3.3 單行引號字串

- 雙引號 `"`（`U+0022`）僅在 token 開頭開啟引號字串；裸鍵或裸值中途出現的 `"`（如 `a"b`）是普通字面字元。
- 引號字串只限**單行**：在閉合 `"` 之前遇到 `LF` 或 EOF 報 `E-SYNTAX`。
- 引號字串內，`""`（連續兩個雙引號）表示一個字面 `"`；下一個單獨的 `"` 關閉該字串。
- 反斜線 `\` 無任何轉義含義，`"\d+"` 解碼為 `\d+`，`"\"` 解碼為 `\`。
- 閉合 `"` 之後，僅允許緊接 `WSP`、構造帶主值容器的 `{` 或 `[`（限值表達式位置），或當前語境的分隔符（行尾／行尾註釋、`,`、`]`、`}`、`/`，或鍵之後的算子）；跟隨任何其它字元（如 `"a"b`）報 `E-SYNTAX`。

~~~ini
empty = ""
quote = """"
regex = "\d+"
bare  = a"b
~~~

四鍵的主值依次為空字串、`"`、`\d+` 與 `a"b`。

### 3.4 鍵與模板名

**鍵**（`Key`）在節頭路徑段、節內語句左值與 `{...}` 表字面量條目中採用完全一致的詞法與正規化規則：

- **引號鍵 `"..."`**：解碼後的字串原樣作為正規化鍵 `K`（保留大小寫、首尾空白，允許空鍵 `""`；`"@foo"` 是普通鍵 `@foo` 而非模板）。
- **裸鍵**：
  - 去除首尾 `WSP` 後不得為空。
  - 首字元不得為 `"`、`@`、`!`、`<`、`>`、`[`、`]`、`{`、`}`、`/`、`,`、`=` 或 `;`。
  - 後續字元不得含 `[`、`]`、`{`、`}`、`/`、`,` 或 `=`（遇到 `1*WSP ";"` 則進入行尾註釋並結束該 token；無前導空白的 `a;b` 合法）。
  - **左值算子邊界**：在語句或表條目左側掃描裸鍵時，遇到第一個 `+=`、`^=`、`-=` 或 `=` 即結束裸鍵。因此 `c+= [1]` 解析為鍵 `c` 與算子 `+=`；`c+ = 1`（`+` 與 `=` 之間有空白）解析為鍵 `c+` 與算子 `=`；`- = fullwidth` 解析為鍵 `-` 與算子 `=`。
  - **正規化**：去除首尾 `WSP`，保留內部 `WSP` 原樣，並將 ASCII 大寫字母 `A–Z`（`0x41..0x5A`）折疊為 ASCII 小寫 `a–z`（`0x61..0x7A`）。非 ASCII 字元不作大小寫折疊，亦不作 Unicode 正規化（NFC／NFD）。

**模板名**（`@name`）：

- 以 `@` 開頭，緊接（無 `WSP`）至少一個 `tpl-char`。`tpl-char` 為除 C0 控制字元與 DEL（`U+0000..U+001F`、`U+007F`）、`WSP`、`"`、`;`、`,`、`=`、`/`、`[`、`]`、`{`、`}`、`!`、`<`、`>`、`@` 以外的任意 Unicode 純量值。
- 模板名正規化時將 ASCII `A–Z` 折疊為 `a–z`。單獨的 `@`、`@"..."` 或 `@` 後接非法字元報 `E-SYNTAX`。

## 4. 值與容器

### 4.1 多行文本塊（`|`）

多行文本塊**僅**在賦值語句 `target =` 或節頭賦主值 `[P] =` 的 `=` 右側為空（至行尾前僅有 `0*WSP` 與可選註釋）時檢查；`+=`、`^=`、`-=` 以及 `{...}` 內部的 `=` 均不觸發：

1. 檢查**緊鄰的下一行**（不跳過空行或註釋行）：
   - 若該行略去 `0*WSP` 後不以 `|`（`U+007C`）開頭，或已達 EOF，則該空右值求值為空字串標量 `(value = "", children = None)`。
   - 若該行略去 `0*WSP` 後以 `|` 開頭，則進入多行文本塊，連續收集所有略去行首 `0*WSP` 後以 `|` 開頭的行，直至遇到首個非 `|` 開頭的行（含空行、註釋行、節頭或語句）或 EOF 為止。
2. 每個 `|` 行必須符合以下兩種格式之一，否則報 `E-SYNTAX`（如 `|text` 或 `|` 後直接接 `HTAB`）：
   - `*WSP "|"` 後緊接 `LF` 或 EOF：貢獻空行 `""`。
   - `*WSP "|" %x20 *rest`：剝去行首 `*WSP`、`|` 及緊隨的**恰好一個** ASCII 空格（`U+0020`），將其後直至 `LF`／EOF 的 `*rest` 原樣收入（保留前導與尾隨空白、`;`、`"`、`[]`、`{}`，不識別行尾註釋）。
3. 將收集的各行以 `"\n"`（`LF`）連接為單一字串，末尾不自動附加額外 `LF`。

~~~ini
poem =
  | 關關雎鳩 ; 此處分號不是註釋
  |
  |   在河之洲
~~~

`poem` 的主值為 `"關關雎鳩 ; 此處分號不是註釋\n\n  在河之洲"`。

### 4.2 值表達式

值表達式出現在**行級右值**（語句 `=`、`+=`、`^=`、`-=` 右側）或**容器內聯項**（`[...]` 的元素，或 `{...}` 內 `=`／`+=` 的右側）：

1. **模板引用 `@name`**：
   - 在 `templates` 中查找正規化後的 `name`（不存在則報 `E-REF`），返回該模板節點的**深拷貝快照**，且始終作為單一節點（在列表中引用列表模板不會隱式展平：`[@row1, @row2]` 產生含兩個子列表的列表）。
   - `@name` 後不得緊接 `{` 或 `[`（`@name { ... }` 報 `E-SYNTAX`；混入模板應寫作 `{ += @name, ... }`）。
2. **引號起首 `"..."`**：
   - 解碼單行引號字串得 `S`，略去同行後續 `0*WSP`：
     - 若緊接 `{` 或 `[`：解析容器字面量 `C`，得帶主值容器 `(value = S, children = C)`。
     - 若已達當前值表達式邊界：得純標量 `(value = S, children = None)`。
     - 若緊接其它字元：報 `E-SYNTAX`。
3. **容器起首 `{ ... }` 或 `[ ... ]`**：
   - 解析容器字面量 `C`，得無主值容器 `(value = null, children = C)`。
4. **裸值起首**（首個非 `WSP` 字元不為 `"`、`@`、`{`、`[`、`}`、`]`、`;`，且在容器內聯項中亦不為 `,`）：
   - 在當前行向後掃描（遇 `1*WSP ";"` 行尾註釋前停止），直至遇到 `{`、`[`、`}`、`]`、`LF`／EOF，或（僅在容器內聯項中）`,`：
     - 若停在並非閉合當前外層內聯容器的 `}` 或 `]` 上：報 `E-SYNTAX`（裸值內絕不允許未加引號的 `[`、`]`、`{`、`}`）。
     - 去除所掃描片段的首尾 `WSP` 得非空字串 `S`。
     - 若停在 `{` 或 `[` 上：解析容器字面量 `C`，得帶主值容器 `(value = S, children = C)`。
     - 否則：得純標量 `(value = S, children = None)`。
   - 在行級右值中，`,`、`=`、`/`、`:`、`!`、`<`、`>` 皆為裸值普通字元（如 `greeting = Hello, world!`、`url = https://a.com?x=1&y=2`）；以 `;` 開頭的字串值須加引號寫作 `";foo"`（`a =;foo` 與 `[;foo]` 均報 `E-SYNTAX`）。
5. **容器閉合後的尾隨檢查**：
   - 行級右值中，最外層閉合 `}` 或 `]` 之後至 `LF`／EOF 前僅允許 `0*WSP` 與可選行尾註釋；出現多餘字元（如 `[1, 2] extra`）報 `E-SYNTAX`。
   - 容器內聯項中，閉合 `}` 或 `]` 之後僅允許 `0*WSP` 接分隔符（`,` 或換行／註釋）或外層閉合括號。

~~~ini
mode = 0 { labels = [中文, English] }
pair = quote [「, 」]
~~~

`mode` 為 `(value = "0", children = Map([("labels", List(["中文", "English"]))]))`，`pair` 為 `(value = "quote", children = List(["「", "」"]))`。

### 4.3 容器字面量與括號嵌套深度上限

- **分隔符與空項禁令**：
  - `[...]` 與 `{...}` 可跨越多行；token 之間的空行與 `;` 註釋行予以忽略。
  - 項與項之間以 `,` 或 `LF` 分隔（`,` 後接換行／空行／註釋行視為單一分隔符）；閉合 `]` 或 `}` 前允許一個尾逗號。
  - 空列表項（`[,]`、`[, a]`、`[a, , b]`）與空內聯右值（`{ k = }`、`{ k = , b = 1 }`、`{ k = \n b = 1 }`）均報 `E-SYNTAX`；括號內空字串必須顯式寫作 `""`。
- **表字面量 `{ ... }` 的允許條目**：
  - 在新建空 `Map` 上由左至右依序求值：
    1. `key = inline_val`：寫入或原位覆寫正規化鍵 `K`。同一 `{...}` 內鍵重複時，後寫者原位覆寫先寫者。
    2. `+= inline_val`（無左鍵混入）：`inline_val` 求值結果的 `children` 必須為 `Map`（否則報 `E-TYPE`），將其鍵值對依序淺層併入當前表（既有鍵原位覆寫，新鍵追加於表尾）。若外層字面量未寫顯式主值（如 `{ += @tpl }`）且當前節點 `value` 仍為 `null`，則繼承 `inline_val.value`；若外層已寫顯式主值（如 `head { += @tpl }`），則保留外層顯式主值 `head`。
  - `{ ... }` 內禁止使用 `k +=`、`k ^=`、`k -=` 與 `!k`，違者報 `E-SYNTAX`。
- **括號嵌套深度上限（3 層）**：
  - 值字面量之外，括號深度 `d = 0`（節頭 `[...]` 與 `![...]` 不計入 `d`）。
  - 每開啟一個容器字面量 `{` 或 `[`，`d` 加 `1`；閉合對應的 `}` 或 `]`，`d` 減 `1`。
  - `d` 的上限為 **3**：開啟任何會使 `d` 達到 `4` 的字面量 `{` 或 `[` 時，立即報 `E-DEPTH`。此上限僅約束源碼字面量括號層數，不限制節路徑深度或 `@name` 模板展開後的運行時樹深。

## 5. 節與游標

略去行首 `0*WSP` 後以 `[` 或 `![` 開頭的行是節頭指令。

### 5.1 根節頭 `[]`

- 語法：`*WSP "[" *WSP "]" opt-trail`（`opt-trail` 為 `*WSP` 與可選行尾註釋）。
- 效果：將 `current_map` 重置為 `root`，`cursor` 重置為 `Append`。
- `[] = ...` 與 `![]` 均報 `E-SYNTAX`。

### 5.2 節路徑語法

非空節頭內的路徑由 `/` 分隔的若干段（`seg_1 / ... / seg_n`，`n >= 1`）組成，`/` 兩側的 `WSP` 予以忽略。空路徑段（`[/a]`、`[a/]`、`[a//b]`）報 `E-SYNTAX`。

各段允許的形式：

- 首段 `seg_1`：`@name`、`Key`，或（僅當 `n == 1` 且在 `[...]` 中）錨點段 `<Key`／`>Key`。
- 中間段（`1 < i < n`）：僅限 `Key`（出現 `@name`、`<` 或 `>` 報 `E-SYNTAX`）。
- 末段 `seg_n`（當 `n >= 2`）：`Key`，或（僅限 `[...]`，禁止出現在 `![...]`）錨點段 `<Key`／`>Key`。
- 錨點段 `<Key` 或 `>Key` 中，`<` 或 `>` 後允許 `0*WSP`，後接一個 `Key`（裸鍵或引號鍵；後接 `@name` 報 `E-SYNTAX`）。

### 5.3 標準節頭 `[P]` 與節頭賦主值 `[P] = head`

對不含錨點的標準路徑 `P = seg_1 / ... / seg_n`：

1. **確定起點**：若 `seg_1` 為 `@tpl`，從 `templates` 出發並以正規化模板名 `tpl` 為首個查找鍵；否則從 `root` 出發並以正規化鍵 `seg_1` 為首個查找鍵。
2. **逐段導航與升級**：對路徑上的每個鍵 `k`：
   - 若父表中不存在 `k`：在父表**末尾追加**新節點 `(value = null, children = Map([]))`，並前進至該節點。
   - 若父表中已存在節點 `N`：
     - `N.children == Map`：直接前進至 `N`。
     - `N.children == None`：將 `N.children` **原位升級**為空表 `Map([])`，保留 `N.value` 不變，並前進至 `N`。
     - `N.children == List`：報 `E-TYPE`。
3. 將 `current_map` 設為最終到達的目標節點 `target`，`cursor` 設為 `Append`。
4. **節頭賦主值**：若閉合 `]` 後接 `*WSP "="`：
   - `=` 右側允許四種主值來源：空右值（按 §4.1 檢查下一行是否為 `|` 多行文本塊，否則為 `""`）、單行引號字串 `"..."`、遵循 §4.2 第 4 條首字元與字元限制且**不含 `{` 與 `[`** 的單行裸標量（寫作 `[P] =;foo`、`[P] = {...}`、`[P] = [...]`、`[P] = h {...}`、`[P] = h [...]` 均報 `E-SYNTAX`），或模板引用 `@ref`。
   - 若為 `@ref`：查找 `templates[ref]`（不存在報 `E-REF`）；若該模板節點的 `children != None`，報 `E-TYPE`；否則取其 `value` 字串。
   - 將 `target.value` 設為所得字串，**保留 `target` 表內已有的全部子鍵不變**。

### 5.4 錨點插隊節頭 `[P / <anchor]` 與 `[P / >anchor]`

- 閉合 `]` 後不得接 `=`（如 `[<a] = x` 報 `E-SYNTAX`）。
- 若有前綴路徑 `P`，先按 §5.3 第 1–2 步導航至父表 `M`；若無前綴（即 `[<anchor]` 或 `[>anchor]`），父表 `M` 為 `root`。
- 在 `M` 中查找正規化錨點鍵 `anchor`：
  - 若 `M` 中不存在 `anchor`：報 `E-NOMATCH`。
  - 設 `anchor` 在 `M` 中的當前 0 起始序位為 `idx`。將 `current_map` 設為 `M`；對 `<anchor` 設 `cursor = Index(idx)`，對 `>anchor` 設 `cursor = Index(idx + 1)`。
- **`current_map` 的游標維護規則**：
  - **更新既有鍵 `k`**：原位修改 `k` 的節點，`cursor` **保持不變**。
  - **插入新鍵 `k`**：
    - `cursor == Append`：追加於 `current_map` 末尾。
    - `cursor == Index(c)`：插入於序位 `c`，隨後將 `cursor` 更新為 `Index(c + 1)`（使連續寫入的多個新鍵嚴格保持由上而下的相對順序）。
  - **刪除鍵 `!k`**：若 `k` 存在且位於序位 `d`，移除該項；若此時 `cursor == Index(c)` 且 `d < c`，將 `cursor` 更新為 `Index(c - 1)`。

### 5.5 路徑刪除節頭 `![P]`

- 語法：`*WSP "![" *WSP path *WSP "]" opt-trail`（`path` 非空、不含 `<`／`>`，且 `]` 後不得接 `=`）。
- 執行：按 `seg_1` 是否為 `@tpl` 選擇從 `templates` 或 `root` 出發，沿 `seg_1 .. seg_{n-1}` 逐段向下查找：
  - 若任一中間段不存在，或其 `children == None`：不作任何修改（冪等空操作）。
  - 若任一中間段（即 `seg_n` 的直接或間接父節點）的 `children == List`：報 `E-TYPE`。
  - 到達 `seg_{n-1}` 的 `Map` 後，若其中存在末段鍵 `seg_n`（無論 `seg_n` 本身是標量、列表或表），將其移除；若不存在則為空操作。
- **狀態重置**：無論 `![P]` 是否實際刪除了節點，執行完畢後**一律將 `current_map` 重置為 `root`、`cursor` 重置為 `Append`**。

## 6. 語句與補丁算子

非空、非註釋且非節頭的行即為節內語句，分為三類：

### 6.1 鍵與模板刪除（`!target`）

- 語法：`*WSP "!" *WSP (@name / Key) opt-trail`（`!` 後不得緊接 `[`，亦不得帶 `= rhs`；`!k = v` 報 `E-SYNTAX`）。
- `!@tpl`：若 `templates` 中存在 `tpl` 則移除，否則為空操作；`current_map` 與 `cursor` 不變。
- `!key`：若 `current_map` 中存在正規化鍵 `K` 則移除並按 §5.4 修正 `cursor`，否則為空操作。

### 6.2 無左鍵表混入（`+= rhs`）

- 語法：`*WSP "+=" *WSP value_expr opt-trail`（右值不得為空，不觸發 `|` 塊）。
- 求值 `value_expr` 得 `rhs`。`rhs.children` 必須為 `Map`，否則報 `E-TYPE`。
- **主值處理**：
  - 若 `current_map` 為 `root` 且 `rhs.value != null`：報 `E-TYPE`（`root` 不得有主值）。
  - 若 `current_map` 不為 `root`、`current_map.value == null` 且 `rhs.value != null`：將 `current_map.value` 設為 `rhs.value`（若 `current_map.value` 已有非 `null` 主值，則保留原主值不被混入覆蓋）。
- **子鍵淺合併**：按 `rhs.map` 的鍵序逐對取出 `(k, v)`，深拷貝 `v`：若 `k` 已存在於 `current_map`，原位替換該鍵的值；若 `k` 為新鍵，按 `current_map` 的 `cursor` 插入並推進 `cursor`。

### 6.3 具名目標語句（`target <op> rhs`）

**目標容器定位**：

- 若 `target` 為 `@tpl`：目標容器為 `templates`、目標鍵為正規化 `tpl`、新鍵插入方式固定為追加至 `templates` 表尾；**不改變 `current_map` 與 `cursor`**（即使在普通數據節 `[S]` 內定義 `@tpl = ...`，亦直達全局 `templates` 而絕不污染 `[S]`）。
- 若 `target` 為 `Key`：目標容器為 `current_map`、目標鍵為正規化 `K`、新鍵插入位置遵循 `current_map` 的 `cursor`（§5.4）。

四種算子語義如下：

1. **賦值替換 `=`**：
   - 求值 `rhs`（右值為空時按 §4.1 處理 `|` 塊或空字串 `""`）。
   - 若目標鍵已存在，原位整顆替換為 `rhs`；若不存在，於插入位置建立該鍵。
2. **追加／淺合併 `+=`**：
   - 求值非空 `rhs`（不觸發 `|` 塊）。`rhs.children` 必須為 `List` 或 `Map`（若為 `None` 報 `E-TYPE`）。
   - **當 `rhs.children == List`**：
     - 目標鍵不存在：於插入位置寫入 `(value = rhs.value, children = clone(rhs.list))`。
     - 目標鍵已存在為節點 `T`：
       - `T.children == Map`：報 `E-TYPE`。
       - `T.children == None`：將 `T.children` 原位升級為空列表 `List([])`（保留原 `T.value`）。
       - 將 `clone(rhs.list)` 依序追加至 `T.list` 末尾；若 `rhs.value != null`，將 `T.value` 更新為 `rhs.value`（否則保留 `T.value`）。
   - **當 `rhs.children == Map`**：
     - 目標鍵不存在：於插入位置寫入 `(value = rhs.value, children = clone(rhs.map))`。
     - 目標鍵已存在為節點 `T`：
       - `T.children == List`：報 `E-TYPE`。
       - `T.children == None`：將 `T.children` 原位升級為空表 `Map([])`（保留原 `T.value`）。
       - 若 `rhs.value != null`，將 `T.value` 更新為 `rhs.value`（否則保留 `T.value`）。
       - 將 `rhs.map` 依序淺層併入 `T.map`（既有鍵原位替換，新鍵追加於 `T.map` 末尾）。
3. **列表頭插 `^=`**：
   - 求值非空 `rhs`（不觸發 `|` 塊）。`rhs.children` 必須為 `List`（否則報 `E-TYPE`）。
   - 目標鍵不存在：於插入位置寫入 `(value = rhs.value, children = clone(rhs.list))`。
   - 目標鍵已存在為節點 `T`：
     - `T.children == Map`：報 `E-TYPE`。
     - `T.children == None`：將 `T.children` 原位升級為空列表 `List([])`（保留原 `T.value`）。
     - 將 `clone(rhs.list)` 按其自身順序插入 `T.list` 開頭（例如 `[c]` 經 `^= [a, b]` 後變為 `[a, b, c]`）；若 `rhs.value != null`，將 `T.value` 更新為 `rhs.value`。
4. **列表摘除 `-=`**：
   - 求值非空 `rhs`（不觸發 `|` 塊）。`rhs.children` 必須為 `List`（否則報 `E-TYPE`；`rhs.value` 予以忽略）。
   - 目標鍵不存在：**空操作**（冪等，不建立新鍵）。
   - 目標鍵已存在為節點 `T`：
     - `T.children == Map` 或 `T.children == None`：報 `E-TYPE`。
     - `T.children == List`：自 `T.list` 中移除所有與 `rhs.list` 任一元素深度相等（§2.2）的元素，保留其餘元素原相對順序及 `T.value` 不變。

## 7. 模板

模板提供文件內的純結構複用，遵循四條規則：

1. **全局隔離作用域**：所有以 `@tpl` 為目標的語句（`@tpl = ...`、`@tpl += ...`、`@tpl ^= ...`、`@tpl -= ...`、`!@tpl`）以及首段為 `@tpl` 的節頭（`[@tpl]`、`[@tpl / sub]`、`![@tpl / sub]`）皆直接讀寫全局 `templates` 表，與當前所處數據節無關，且 `templates` 絕不出現在最終輸出的 `root` 樹中。
2. **先定義後使用**：在值表達式或節頭賦主值中引用 `@tpl` 時，`tpl` 必須已存在於此刻的 `templates` 中；引用未定義或已被 `!@tpl`／`![@tpl]` 刪除的模板報 `E-REF`。
3. **深拷貝快照語義**：引用 `@tpl` 取得的是求值當下該模板節點的完整深拷貝快照。此後對 `@tpl` 的修改、覆寫或刪除，絕不影響先前已寫入數據樹或其它模板的節點。
4. **無隱式展平**：`@tpl` 恆求值為單一節點。在列表 `[ @a, @b ]` 中引用列表模板會得到嵌套子列表；若欲將列表模板的元素併入目標列表，應使用列表算子 `list += @a` 或 `list ^= @a`。

## 8. 錯誤

實作必須拒絕任何違反本規範語法或求值約束的輸入，並區分以下五類標準錯誤碼：

| 代碼 | 含義 |
|---|---|
| `E-SYNTAX` | 非法 UTF-8；未閉合或跨行引號；引號或容器閉合後尾隨雜字；裸值含裸 `[]{}`；非法節頭（`[]=x`、`![]`、`[<a]=x`、`[P]={...}`）；`!k=v`；空路徑段；括號內空項或空右值（`[,]`、`{k=}`）；`{}` 內出現禁用算子；非法 `|` 行；非法 `@` 模板名。 |
| `E-DEPTH` | 容器字面量（`{` 或 `[`）嵌套深度超過 3 層。 |
| `E-TYPE` | 節頭或刪除路徑穿越／打開 `List`；`[P] = @tpl` 引用非純標量模板；向 `root` 無左鍵混入帶主值的表；算子與目標或右值容器種類不相容（`Map` 與 `List` 混用、標量上執行 `-=`、`+=`／`^=`／`-=` 右值為純標量）。 |
| `E-REF` | 引用未定義或已刪除的模板 `@name`。 |
| `E-NOMATCH` | 錨點節頭 `[P / <anchor]` 或 `[P / >anchor]` 中的錨點鍵在目標表中不存在。 |

## 9. 完整例子

以下將基礎設定與用戶補丁以 `[]` 串接為單一輸入：

~~~ini
@nav_keys = [
  { accept = [Tab, Down], send = Next },
  { accept = [Up], send = Prev },
]

[schema] = imfia
name = 預設方案
switches = [
  ascii { states = [中, En] },
  full_shape { states = [半, 全] },
]

[engine]
processors = [key_binder, speller, punctuator, selector]
bindings = @nav_keys

[punct]
"/" = [／, ÷]

; --- 用戶補丁 ---
[]
[schema]
name = 自訂方案

[engine / <bindings]
translator = table_translator

[engine]
processors ^= [lua_processor]
processors -= [punctuator]
bindings += [{ accept = [Return], send = Commit }]

![punct]
~~~

求值後，`root` 含兩個頂層鍵 `schema` 與 `engine`（`punct` 已被 `![punct]` 移除，全局模板 `@nav_keys` 不進入輸出）：

- `schema`：主值保持 `"imfia"`，子鍵依序為 `name = "自訂方案"` 與 `switches`（含兩個分別帶主值 `"ascii"` 與 `"full_shape"` 的表節點）。
- `engine`：主值為 `null`，子鍵依序為：
  1. `processors`：`["lua_processor", "key_binder", "speller", "selector"]`。
  2. `translator`：`"table_translator"`（由 `[engine / <bindings]` 插隊至 `bindings` 之前）。
  3. `bindings`：共 3 張快捷鍵表，每張表內的 `accept` 列表恰為第 3 層括號字面量。
