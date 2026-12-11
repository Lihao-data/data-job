// 面试版 LRU -- 照着敲，不要复制粘贴
// 目标：看到 "1 expect 1 / -1 expect -1 / 3 expect 3" 就停

#include <iostream>
#include <unordered_map>
using namespace std;

struct Node {
    int key, val;
    Node* prev;
    Node* next;
    Node(int k, int v) : key(k), val(v), prev(nullptr), next(nullptr) {}
};

class LRUCache {
    int cap, sz;
    Node* head;              // sentinel, not a real node
    Node* tail;              // sentinel
    unordered_map<int, Node*> mp;

public:
    LRUCache(int capacity) : cap(capacity), sz(0) {
        head = new Node(0, 0);
        tail = new Node(0, 0);
        head->next = tail;
        tail->prev = head;
    }

    void removeNode(Node* p) {
        p->prev->next = p->next;
        p->next->prev = p->prev;
    }

    void addToHead(Node* p) {
        p->next = head->next;      // 1
        p->prev = head;            // 2
        head->next->prev = p;      // 3
        head->next = p;            // 4  <-- must be last
    }

    void moveToHead(Node* p) {
        removeNode(p);
        addToHead(p);
    }

    int get(int key) {
        auto it = mp.find(key);
        if (it == mp.end()) return -1;
        moveToHead(it->second);
        return it->second->val;
    }

    void put(int key, int value) {
        auto it = mp.find(key);
        if (it != mp.end()) {                 // case 1: key exists
            it->second->val = value;
            moveToHead(it->second);
            return;
        }

        Node* node = new Node(key, value);    // case 2: new, not full
        addToHead(node);
        mp[key] = node;
        sz++;

        if (sz > cap) {                       // case 3: full, evict tail
            Node* last = tail->prev;
            mp.erase(last->key);
            removeNode(last);
            delete last;
            sz--;
        }
    }
};

int main() {
    LRUCache c(2);
    c.put(1, 1);
    c.put(2, 2);
    cout << c.get(1) << " expect 1" << endl;
    c.put(3, 3);
    cout << c.get(2) << " expect -1" << endl;
    cout << c.get(3) << " expect 3" << endl;
    return 0;
}
