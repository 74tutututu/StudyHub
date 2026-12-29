import test from "node:test";
import assert from "node:assert/strict";
import { createDemo } from "./api.mjs";

function classroom() {
  const respond = createDemo();
  return (path, token, body, method = body ? "POST" : "GET") =>
    respond(
      new Request("http://localhost/api/" + path, {
        method,
        headers: token ? { Authorization: "Bearer " + token } : {},
        body: body instanceof FormData ? body : JSON.stringify(body),
      }),
    );
}

test("demo files require membership and only the owner sees the code", async () => {
  const call = classroom();
  const { token } = await (
    await call("auth/login", null, { name: "陈雨" })
  ).json();
  const { id } = await (
    await call("courses", "demo-owner", { title: "Networks" })
  ).json();
  const [{ code }] = await (await call("courses", "demo-owner")).json();
  const path = "courses/" + id + "/notes";
  const form = new FormData();
  form.append("file", new File(["UDP"], "notes.md"));
  assert.equal((await call(path)).status, 401);
  assert.equal((await call(path, token)).status, 403);
  const saved = await (await call(path, "demo-owner", form)).json();
  assert.equal((await call(path, "demo-owner", form)).status, 409);
  const file = path + "/" + saved.id;
  assert.equal((await call(file, token)).status, 403);
  assert.equal(
    (await call("courses/join", token, { code: "bad" })).status,
    404,
  );
  assert.deepEqual(await (await call("courses/join", token, { code })).json(), {
    id,
  });
  const [joined] = await (await call("courses", token)).json();
  assert.equal(joined.code, null);
  assert.equal(await (await call(file, token)).text(), "UDP");
});

test("member lists count ready notes and protect the course owner", async () => {
  const call = classroom();
  const student = "demo-student";
  const owner = "demo-owner";
  await call("courses/join", student, { code: "net-2026" });
  const list = "courses/2/members";
  const members = await (await call(list, student)).json();
  assert.deepEqual(members, [
    { id: 1, name: "林一", uploads: 3 },
    { id: 2, name: "陈雨", uploads: 0 },
  ]);
  assert.equal(
    (await call(list + "/1", student, undefined, "DELETE")).status,
    403,
  );
  assert.equal(
    (await call(list + "/1", owner, undefined, "DELETE")).status,
    403,
  );
  assert.equal(
    (await call(list + "/2", owner, undefined, "DELETE")).status,
    200,
  );
  assert.equal((await call("courses/2/access", student)).status, 403);
});

test("likes and stars belong to one member and deleted samples cannot be used for a new quiz", async () => {
  const call = classroom();
  const student = "demo-student";
  const owner = "demo-owner";
  const path = "courses/2/notes";
  await call("courses/join", student, { code: "net-2026" });
  for (const kind of ["like", "like", "star"])
    assert.equal(
      (await call(path + "/3/" + kind + "?on=true", student, undefined, "POST"))
        .status,
      200,
    );
  const [mine] = await (await call(path, student)).json();
  const [theirs] = await (await call(path, owner)).json();
  assert.equal(mine.likes, 1);
  assert.equal(mine.liked, true);
  assert.equal(mine.starred, true);
  assert.equal(theirs.starred, false);
  assert.equal(theirs.liked, false);
  assert.equal(
    (await call(path + "/3", student, undefined, "DELETE")).status,
    403,
  );
  assert.equal(
    (await call(path + "/3", owner, undefined, "DELETE")).status,
    200,
  );
  assert.equal((await call(path + "/3", owner)).status, 404);
  assert.equal(
    (await call("../review/2/exams", student, { query: "HTTP" })).status,
    422,
  );
});

test("transfer rotates the invite and only the new owner may archive", async () => {
  const call = classroom();
  const path = "courses/2";
  const owner = "demo-owner";
  const member = "demo-student";
  const join = () => call("courses/join", member, { code: "net-2026" });
  await join();
  assert.equal((await call(path, member, undefined, "DELETE")).status, 403);
  assert.equal(
    (await call(path, owner, { title: " TCP " }, "PATCH")).status,
    200,
  );
  assert.equal(
    (await call(path + "/owner", owner, { student: 2 }, "PUT")).status,
    200,
  );
  assert.equal((await join()).status, 404);
  const [course] = await (await call("courses", member)).json();
  assert.equal(course.title, "TCP");
  assert.notEqual(course.code, "net-2026");
  assert.equal((await call(path, owner, undefined, "DELETE")).status, 403);
  assert.equal((await call(path, member, undefined, "DELETE")).status, 200);
  assert.equal((await call(path + "/access", owner)).status, 403);
  assert.equal(
    (await call("courses/join", owner, { code: course.code })).status,
    404,
  );
});
