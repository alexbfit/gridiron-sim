for UA in "Python-urllib/3.11" "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"; do
for u in "https://www.draftkings.com/lobby/getcontests?sport=NBA" "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=70&draftGroupId=158260" "https://api.draftkings.com/draftgroups/v1/draftgroups/158260/draftables" "https://www.draftkings.com/"; do
echo "== UA=$UA $u"; curl -s -D /tmp/h -o /tmp/b -w "HTTP %{http_code}\n" -A "$UA" "$u"; grep -iE "^(server|x-cache|akamai|cf-|x-akamai|x-reference|content-type)" /tmp/h; head -c 300 /tmp/b | tr -d '\r'; echo
done; done
echo "runner IP: $(curl -s https://api.ipify.org)"
