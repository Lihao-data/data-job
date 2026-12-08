// ============================================================
// 面试手写代码全集（全部编译验证过）
// 编译：cl /EHsc /utf-8 all.cpp
// ============================================================
#include <iostream>
#include <vector>
#include <string>
#include <queue>
#include <algorithm>
#include <unordered_map>
#include <cstring>
using namespace std;

// ============ 1. 栈（数组实现） ============
class Stack {
    int data[100];
    int top;                        // 指向下一个空位
public:
    Stack() : top(0) {}
    bool push(int x) {
        if (top == 100) return false;   // 栈满
        data[top++] = x;
        return true;
    }
    bool pop() {
        if (top == 0) return false;     // 栈空
        --top;
        return true;
    }
    int peek() const { return data[top - 1]; }   // 调用前必须保证非空
    bool empty() const { return top == 0; }
    int size() const { return top; }
};

bool isMatch(const string& s) {
    Stack st;
    for (char c : s) {
        if (c == '(' || c == '[' || c == '{') { st.push(c); }
        else if (c == ')' || c == ']' || c == '}') {
            if (st.empty()) return false;
            char t = (char)st.peek();
            if ((c == ')' && t != '(') || (c == ']' && t != '[') || (c == '}' && t != '{'))
                return false;
            st.pop();
        }
    }
    return st.empty();      // 扫完必须为空："(" 这种要判 false
}

// ============ 2. 环形队列 ============
class RingQueue {
    static const int CAP = 8;
    int data[CAP];
    int head, tail, cnt;            // 用 cnt 计数，绕开「空和满难区分」
public:
    RingQueue() : head(0), tail(0), cnt(0) {}
    bool push(int x) {
        if (cnt == CAP) return false;
        data[tail] = x;
        tail = (tail + 1) % CAP;
        ++cnt;
        return true;
    }
    bool pop() {
        if (cnt == 0) return false;
        head = (head + 1) % CAP;
        --cnt;
        return true;
    }
    int front() const { return data[head]; }
    int size() const { return cnt; }
    bool empty() const { return cnt == 0; }
};

// ============ 3. 哈希表（链地址法） ============
struct HNode {
    int key, val;
    HNode* next;
    HNode(int k, int v) : key(k), val(v), next(nullptr) {}
};

class HashMap {
    static const int BUCKETS = 8;
    HNode* table[BUCKETS];
    int sz;
    // 负数取模仍是负数，必须再 +BUCKETS 拉回正区间
    int hashIdx(int k) const { return ((k % BUCKETS) + BUCKETS) % BUCKETS; }
public:
    HashMap() : sz(0) { for (int i = 0; i < BUCKETS; ++i) table[i] = nullptr; }
    ~HashMap() {
        for (int i = 0; i < BUCKETS; ++i) {
            HNode* p = table[i];
            while (p) { HNode* n = p->next; delete p; p = n; }
        }
    }
    void put(int key, int val) {
        int b = hashIdx(key);
        for (HNode* p = table[b]; p; p = p->next)
            if (p->key == key) { p->val = val; return; }   // 同 key 覆盖，不新建
        HNode* n = new HNode(key, val);
        n->next = table[b];        // 头插，O(1)
        table[b] = n;
        ++sz;
    }
    bool get(int key, int& out) const {
        int b = hashIdx(key);
        for (HNode* p = table[b]; p; p = p->next)
            if (p->key == key) { out = p->val; return true; }
        return false;
    }
    bool remove(int key) {
        int b = hashIdx(key);
        HNode** pp = &table[b];    // 二级指针：省掉「删头」的特判
        while (*pp) {
            if ((*pp)->key == key) {
                HNode* del = *pp;
                *pp = del->next;
                delete del;
                --sz;
                return true;
            }
            pp = &(*pp)->next;
        }
        return false;
    }
    int size() const { return sz; }
};

// ============ 4. 二叉树 ============
struct TreeNode {
    int val;
    TreeNode* left;
    TreeNode* right;
    TreeNode(int x) : val(x), left(nullptr), right(nullptr) {}
};

void preOrder(TreeNode* r) {
    if (!r) return;
    cout << r->val << " ";
    preOrder(r->left);
    preOrder(r->right);
}
void inOrder(TreeNode* r) {
    if (!r) return;
    inOrder(r->left);
    cout << r->val << " ";
    inOrder(r->right);
}
void postOrder(TreeNode* r) {
    if (!r) return;
    postOrder(r->left);
    postOrder(r->right);
    cout << r->val << " ";
}
// 层序必须用队列，不能用递归
void levelOrder(TreeNode* r) {
    if (!r) return;
    queue<TreeNode*> q;
    q.push(r);
    while (!q.empty()) {
        TreeNode* p = q.front(); q.pop();
        cout << p->val << " ";
        if (p->left) q.push(p->left);
        if (p->right) q.push(p->right);
    }
}
int treeHeight(TreeNode* r) {
    if (!r) return 0;
    return 1 + max(treeHeight(r->left), treeHeight(r->right));
}

// ============ 5. String 类（三法则） ============
class MyString {
    char* data;
    size_t len;
public:
    MyString(const char* s = "") {
        len = strlen(s);
        data = new char[len + 1];
        memcpy(data, s, len + 1);
    }
    // 1) 析构
    ~MyString() { delete[] data; }
    // 2) 拷贝构造：深拷贝。写成浅拷贝的话两个对象共用一个 data，先析构的那个把内存还给系统，
    //    后析构的会 double free 直接崩
    MyString(const MyString& o) {
        len = o.len;
        data = new char[len + 1];
        memcpy(data, o.data, len + 1);
    }
    // 3) 拷贝赋值：先判自赋值，再释放旧内存，再深拷贝
    MyString& operator=(const MyString& o) {
        if (this == &o) return *this;     // 没有这行，a = a 会先 delete 掉自己的 data 再拷自己，读到已释放内存
        delete[] data;
        len = o.len;
        data = new char[len + 1];
        memcpy(data, o.data, len + 1);
        return *this;
    }
    const char* c_str() const { return data; }
    size_t size() const { return len; }
};

// ============ 6. memcpy / memmove ============
void* myMemcpy(void* dst, const void* src, size_t n) {
    char* d = (char*)dst;
    const char* s = (const char*)src;
    while (n--) *d++ = *s++;
    return dst;
}
// memcpy 遇到内存重叠结果未定义；memmove 要判断方向
void* myMemmove(void* dst, const void* src, size_t n) {
    char* d = (char*)dst;
    const char* s = (const char*)src;
    if (d < s) {                       // 目标在前：正序复制安全
        while (n--) *d++ = *s++;
    }
    else if (d > s) {                  // 目标在后：必须倒序，否则前面的数据被覆盖
        d += n; s += n;
        while (n--) *--d = *--s;
    }
    return dst;
}

// ============ 测试 ============
int main() {
    cout << "=== 栈 + 括号匹配 ===" << endl;
    cout << isMatch("([)]") << " expect 0" << endl;
    cout << isMatch("([])") << " expect 1" << endl;
    cout << isMatch("(") << " expect 0" << endl;
    cout << isMatch("") << " expect 1" << endl;

    cout << "=== 环形队列 ===" << endl;
    RingQueue q;
    for (int i = 1; i <= 3; ++i) q.push(i);
    q.pop(); q.pop();
    for (int i = 4; i <= 6; ++i) q.push(i);
    cout << "front=" << q.front() << " expect 3, size=" << q.size() << " expect 4" << endl;

    cout << "=== 哈希表 ===" << endl;
    HashMap h;
    for (int i = 0; i < 20; ++i) h.put(i * 8, i);   // 全落同一个桶，测冲突
    int v = -1;
    cout << h.get(0, v) << " " << v << " expect 1 0" << endl;
    cout << h.get(152, v) << " " << v << " expect 1 19" << endl;
    h.put(8, 999);
    h.get(8, v);
    cout << v << " expect 999" << endl;
    bool removed = h.remove(8);   // 分两行：<< 的操作数求值顺序未指定，边改状态边打印会打出依赖实现的数
    cout << removed << " expect 1, size=" << h.size() << " expect 19" << endl;
    h.put(-8, 7);                                   // 负数 key
    cout << h.get(-8, v) << " " << v << " expect 1 7" << endl;

    cout << "=== 二叉树 ===" << endl;
    TreeNode* root = new TreeNode(4);
    root->left = new TreeNode(2);
    root->right = new TreeNode(6);
    root->left->left = new TreeNode(1);
    root->left->right = new TreeNode(3);
    cout << "pre:  "; preOrder(root);  cout << "expect 4 2 1 3 6" << endl;
    cout << "in:   "; inOrder(root);   cout << "expect 1 2 3 4 6" << endl;
    cout << "post: "; postOrder(root); cout << "expect 1 3 2 6 4" << endl;
    cout << "level:"; levelOrder(root);cout << "expect 4 2 6 1 3" << endl;
    cout << "height=" << treeHeight(root) << " expect 3" << endl;

    cout << "=== String 三法则 ===" << endl;
    MyString s1("hello");
    MyString s2 = s1;                  // 拷贝构造
    MyString s3("x");
    s3 = s1;                           // 拷贝赋值
    s3 = s3;                           // 自赋值，不能崩
    cout << s1.c_str() << " " << s2.c_str() << " " << s3.c_str() << " expect hello hello hello" << endl;

    cout << "=== memmove 重叠 ===" << endl;
    char buf[16] = "abcdef";
    myMemmove(buf + 2, buf, 4);        // 目标在后，必须倒序
    cout << buf << " expect ababcd" << endl;

    return 0;
}
