import test from "node:test";
import assert from "node:assert/strict";
import { createDemo } from "./api.mjs";

function classroom() {
  const respond = createDemo();
  return (path, token, body) =>
    respond(
      new Request("http://localhost/api/" + path, {
        method: body ? "POST" : "GET",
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
