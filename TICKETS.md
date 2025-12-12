elarin is a 自動做code optimization的系統

1. 自我測試確保程式行為不變
2. 自我設置題目：支持1, 不用過份操心測試不夠完善
3. 自我探索code branches：支持2, 使測試涵蓋所有程式碼與branches (包含mutation testing)
4. 測試資料的儲存與去重：兩筆資料若走得路徑相同, 在太多雷同測試情況底下, prune
5. 自我糾正：在user許可情況下，讓顯而易見的錯誤能夠被揪出並修正（此時會改變程式行為，但是從錯誤改成正確）
6. 簡單易用：user不必輸入不在乎的細節即可使用
7. 自動收集題目：支持1, 線上跑過即可收集題目
8. 能夠最佳化function, module, package
9. 如有需要可以自己下載所需library
10.為code建立vector db以便AI查詢