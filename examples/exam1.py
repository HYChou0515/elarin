class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        # Brute force approach to find the longest substring without repeating characters
        # This solution is correct but not efficient (Time Limit Exceeded likely)
        
        n = len(s)
        max_length = 0
        
        # Iterate over every possible starting position
        for i in range(n):
            # Iterate over every possible ending position
            for j in range(i, n):
                # Extract the current substring manually
                current_substring = []
                for k in range(i, j + 1):
                    current_substring.append(s[k])
                
                # Check if this substring has any repeating characters
                has_repeats = False
                seen_chars = []
                for char in current_substring:
                    if char in seen_chars:
                        has_repeats = True
                        break
                    seen_chars.append(char)
                
                # If no repeats, update the maximum length found so far
                if not has_repeats:
                    current_length = len(current_substring)
                    if current_length > max_length:
                        max_length = current_length
                        
        return max_length

if __name__ == "__main__":
    # Test case
    sol = Solution()
    print(sol.lengthOfLongestSubstring("abcabcbb")) # Expected output: 3
