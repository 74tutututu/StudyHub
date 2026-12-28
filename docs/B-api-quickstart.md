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

## 课程管理（仅当前所有者）

| 请求 | JSON | 成功后 |
| --- | --- | --- |
| `PATCH /api/courses/{id}` | `{"title":"网络实验 II"}` | 名称去除首尾空白；空白或超过 100 字符返回 400。 |
| `PUT /api/courses/{id}/owner` | `{"student":42}` | 仅允许转让给其他现有成员，否则返回 400。邀请码更换，原所有者仍为普通成员，可自行退出。 |
| `DELETE /api/courses/{id}` | 无 | 软删除。所有成员的列表不再显示该课，成员鉴权返回 403，原邀请码加入返回 404。 |

以上成功均为 200，无响应正文。非所有者不能执行这些操作（403）。转让后刷新课程列表获取新的 `owner` 和 `code`。请在独立测试课程中验证删除；不要使用需要保留访问权限的课程。

部署时 `schema.sql` 为既有课程增加可空的 `deleted_at`。历史成员、笔记、Review 记录和外部知识库不会被物理清除，后台不再选取已删除课程的新索引任务；已经开始的外部调用可能完成。**不得直接回退到不检查 `deleted_at` 的旧服务**，否则历史成员可能重新访问已删除的课程。
