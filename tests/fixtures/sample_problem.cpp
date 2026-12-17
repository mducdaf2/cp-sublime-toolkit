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

// Link problem: https://codeforces.com/contest/4/problem/A?locale=en

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios_base::sync_with_stdio(false);
    cin.tie(NULL);
    int w;
    if (!(cin >> w)) return 0;
    if (w % 2 == 0 && w > 2) cout << "YES\n";
    else cout << "NO\n";
    return 0;
}
/*
[CP]
mode (auto / manual) = auto
timeout = 2

[INPUT]
8
[OUTPUT]
YES

[INPUT]
5
[OUTPUT]
NO

*/
