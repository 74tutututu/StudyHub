# Learning API · A、C 快速调用

需要 curl 7.82 或更高版本。按[验收手册](B-manual-acceptance.md)启动后，在一个 Bash 终端逐段执行。使用临时账号，关闭 shell 调试输出。注册和登录返回 id、name、token。下列脚本只保存令牌到变量。状态码输出到 stderr，响应体在 stdout。

## 账号准备

```bash
set +x
base=http://127.0.0.1:18081/api
suffix=$(openssl rand -hex 4)
pw=$(openssl rand -hex 16)
account() {
  curl -sS -H 'Content-Type: application/json' -d "{\"name\":\"$2\",\"password\":\"$pw\"}" "$base/auth/$1"
}
api() {
  local token=$1 path=$2
  shift 2
  curl -sS -w '%{stderr}HTTP %{http_code}\n' -H "Authorization: Bearer $token" "$@" "$base/$path"
}
alice=$(account register "Alice$suffix" | jq -er .token)
bobId=$(account register "Bob$suffix" | jq -er .id)
bob=$(account login "Bob$suffix" | jq -er .token)
charlie=$(account register "Charlie$suffix" | jq -er .token)
```

## 建课和加入

```bash
cid=$(api "$alice" courses --json '{"title":"Java Lab"}' | jq -er .id)
course=courses/$cid
code=$(api "$alice" courses | jq -er --argjson id "$cid" '.[]|select(.id==$id)|.code')
join() { api "$bob" courses/join --json "{\"code\":\"$code\"}"; }
join
api "$bob" "$course/members"
api "$charlie" "$course/access"
```

最后一条预期 403。成员列表的 id 是用户 ID。只有所有者的课程列表返回有效 code。需要下一页时使用 courses?page=1。

## 文件和检索

```bash
work=$(mktemp -d)
printf 'AlphaGuide explains Java transactions.\n' > "$work/alpha.txt"
note=$(api "$bob" "$course/notes" -F "file=@$work/alpha.txt" | jq -er .id)
api "$alice" "$course/notes/$note" -o "$work/copy.txt"
cmp "$work/alpha.txt" "$work/copy.txt" && echo MATCH
for attempt in {1..20}; do
  state=$(api "$bob" "$course/notes" | jq -r --argjson n "$note" '.[] | select(.id==$n) | .state')
  echo "$state"
  [[ $state == READY || $state == FAILED ]] && break
  sleep 1
done
api "$bob" "$course/notes" | jq .
api "$bob" "$course/access"
api "$bob" "$course/sources" --json '{"query":"AlphaGuide","exam":false}' | jq .
```

上传返回笔记 id。列表看 title、bytes、author、state。等到 READY 再执行最后一行。access 和 sources 的 user 应与 Bob 的 ID 一致。sources 数组中每项包含 title、text、note，note 是本地笔记 ID。C 调用时转发当前用户的 Bearer 令牌。

| HTTP | 核对内容 |
|---|---|
| 400 | 空文件、扩展名或凭据格式错误 |
| 401 | 登录失败、未携带或令牌无效 |
| 403 | 非成员、无权移除成员或删除文件 |
| 404 | 邀请码不存在，或指定课程下没有该文件 |
| 409 | 同名用户、同课程重名文件 |
| 413 | 单文件超过 10 MiB，或整个 multipart 超过 11 MiB |
