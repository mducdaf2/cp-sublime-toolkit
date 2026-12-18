/*
     _        __   ____  
  __| | __ _ / _| |___ \ 
 / _` |/ _` | |_    __) |
| (_| | (_| |  _|  / __/ 
 \__,_|\__,_|_|   |_____|
 
- Author: Mai Duc
- Codeforces: daf_2
- GitHub: mducdaf2
*/

// Link problem: https://codeforces.com/problemset/problem/2283/A

#include <bits/stdc++.h> 
using namespace std;

void solve() {
    long long l, r; cin >> l >> r;
    long long ans = 0;
    if (l > 0 || r < 0) {
        ans = abs(r - l);
    } else if (l + r == 0) {
        ans = 0;
    } else {
        ans = abs(abs(r) - abs(l)) - 1;
    }
    cout << ans << '\n';
}

int main(){
    ios_base::sync_with_stdio(false);
    cin.tie(NULL);
    int test_case; cin >> test_case; while (test_case--) {
        solve();
    }
    return 0; 
}
