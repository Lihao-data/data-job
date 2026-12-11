# 华为机考 · ACM 模式速通

## 一、ACM 模式是什么

LeetCode 给你一个**函数签名**，你只填空：

```cpp
class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {  // 框架它给
        // 你只写这里
    }
};
```

ACM 模式**什么都不给**。整份代码从 `#include` 到 `return 0` 全是你的：

```cpp
#include <iostream>     // 自己写
using namespace std;
int main() {            // 自己写
    int n;              // 自己读
    cin >> n;
    // 自己算
    cout << ans;        // 自己输出
    return 0;           // 自己写
}
```

**它不告诉你怎么读入，只告诉你要输出什么。** 这是唯一真正的门槛——算法本身往往不难。

---

## 二、五个必须背下来的读入形态

### 形态 1：单组，固定格式

```
输入：
5
1 2 3 4 5
```

```python
n = int(input())
a = list(map(int, input().split()))
```

```cpp
int n; cin >> n;
vector<int> a(n);
for (int i = 0; i < n; i++) cin >> a[i];
```

### 形态 2：多组，第一行给 T

```
输入：
3
5
1 2 3 4 5
2
10 20
...
```

```python
T = int(input())
for _ in range(T):
    n = int(input())
    a = list(map(int, input().split()))
```

```cpp
int T; cin >> T;
while (T--) {
    int n; cin >> n;
    // ...
}
```

### 形态 3：多组，读到文件结束（**最容易漏**）

```
输入：
5
1 2 3 4 5
3
7 8 9
（没有 T，也没有结束标记）
```

```python
import sys
for line in sys.stdin:
    if not line.strip(): continue
    # 每行处理
```

```cpp
int n;
while (cin >> n) {      // 读到 EOF 自动停
    // ...
}
```

**「没有给 T」就是这种。** 判断方法：题目说「多组输入」但没给组数，或者样例是两个独立案例连着写。

### 形态 4：以 0 或 -1 结束

```cpp
while (cin >> n && n != 0) { }
```

### 形态 5：整行字符串（含空格）

```python
s = input()              # Python 天然按行
```

```cpp
string s;
getline(cin, s);         // 注意：前面有 cin >> 时要先 cin.ignore()
```

**`cin >> s` 遇空格就停，`getline` 才读整行。** 这是 C++ 里最高频的 WA 原因。

---

## 三、语言选择：用 Python，不要用 C++

**这是今晚最重要的一个决定。**

| | Python | C++ |
|---|---|---|
| 读入 | `input().split()` 一行搞定 | `cin` + `vector` + 循环 |
| 大数 | 自动，不会溢出 | 要判 `long long` |
| 字符串 | 切片、`in`、`count` 都是内置 | 要 `substr` / `find` |
| 你的熟练度 | 语法会 | **刚学两天** |

**华为机考自选语言，Python 的时间限制会按语言倍数放宽。** 你 C++ 不熟的代价，在 ACM 模式里会被放大三倍——因为每道题都要从头写完整个程序。

**只有一种情况用 C++**：题目数据量极大（比如 10^6 以上）且 Python 超时。先按 Python 交，超时了再换。

---

## 四、Python 万能模板（背这个就够）

```python
import sys

def main():
    data = sys.stdin.read().split()   # 一次读全部，按空白切开
    if not data:
        return
    idx = 0
    # 例：读 n，再读 n 个数
    n = int(data[idx]); idx += 1
    a = []
    for _ in range(n):
        a.append(int(data[idx])); idx += 1
    # 你的逻辑
    print(sum(a))

main()
```

**为什么用 `sys.stdin.read().split()`：**
- 一次读完全部输入，不用纠结「几组」「有没有 T」
- 用 `idx` 指针往后挪，格式再怪也能啃
- 换行、空格、多行全被 `split()` 抹平

**缺点**：整行字符串含空格时不能这么读（会被切开），那种情况用 `input()`。

---

## 五、C++ 备用模板

```cpp
#include <iostream>
#include <vector>
#include <string>
#include <algorithm>
using namespace std;

int main() {
    ios::sync_with_stdio(false);   // 大数据量必加，能快一倍
    cin.tie(nullptr);

    int n;
    while (cin >> n) {
        vector<int> a(n);
        for (int i = 0; i < n; i++) cin >> a[i];
        // 你的逻辑
        cout << ans << endl;
    }
    return 0;
}
```

**换行用 `endl` 或 `'\n'`**：`endl` 会 flush，慢但安全；`'\n'` 快。数据量小无所谓。

---

## 六、今晚策略（按往年 3 题 / 120 分钟）

| 顺序 | 题 | 分值 | 时间 |
|---|---|---|---|
| 1 | 最简的那道（通常字符串处理/模拟） | 100 | 25 分钟，**必须拿到** |
| 2 | 中等（贪心/DFS/简单 DP） | 200 | 45 分钟 |
| 3 | 最难 | 300 | 剩下时间，**写暴力也交** |

**三条策略：**

1. **第一题不是用来炫技的。** 它是用来保底的。写得丑但过，比写得优雅但 WA 好。
2. **提交后能看到通过率。** 60% 通过说明思路对、边界没处理；0% 说明读入就错了。**看通过率判断问题在哪，比瞎猜快。**
3. **第三题写暴力也交。** 部分用例过了就有分，不交是零。

---

## 七、今晚最容易 WA 的六件事

| 坑 | 症状 |
|---|---|
| 用 `cin >> s` 读含空格的字符串 | 只读到第一个词 |
| `getline` 前面有 `cin >>` 没 `ignore()` | 读到空行 |
| 多组用例只写了一遍（没 `while`） | 只输出第一组 |
| 输出多了个空格/少了换行 | 格式错误，全 0 |
| 用 `int` 存大数 | 溢出，负数结果 |
| 边界没判（n=0、空串、单元素） | 部分用例 WA |

**输出格式比算法更容易挂。** 题目说「每个结果一行」就是一行，「空格分隔」就一个空格，不要自作主张。

---

## 八、现在的安排

| 时间 | 事 |
|---|---|
| 现在–11:30 | **睡一觉**。刚面完，脑子是空的，看什么都进不去 |
| 14:00–15:30 | 背熟 Python 模板，用它写 3 道字符串题（括号匹配、IP 校验、简单模拟） |
| 15:30–17:00 | 2 道 DFS/贪心，只求暴力过 |
| 19:00 后 | 考前 30 分钟，把模板手打一遍，确认能运行 |
| 机考中 | 第一题先拿满，再往后 |

**「随便试试」可以，但随便试试也要用对语言。** 用 C++ 去 ACM 模式，是拿你最弱的一环去开最难的门。
