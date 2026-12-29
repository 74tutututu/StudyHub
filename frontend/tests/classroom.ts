import { expect, type APIRequestContext, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";

export function button(page: Page, name: string) {
  return page.getByRole("button", { name, exact: true });
}

export async function classroom(request: APIRequestContext) {
  async function account(prefix: string) {
    const name = prefix + "_" + randomUUID().slice(0, 8);
    const password = randomUUID();
    const response = await request.post("/api/auth/register", {
      data: { name, password },
    });
    expect(response.ok()).toBeTruthy();
    const { id, token } = await response.json();
    return {
      id,
      name,
      headers: { Authorization: "Bearer " + token },
      async login(page: Page) {
        await page.goto("/");
        await page.getByLabel("用户名").fill(name);
        await page.getByLabel("密码").fill(password);
        await button(page, "登录").click();
        await expect(
          page.getByRole("heading", { name: "网络实验" }),
        ).toBeVisible();
      },
    };
  }
  const owner = await account("owner");
  const member = await account("member");
  const created = await request.post("/api/courses", {
    headers: owner.headers,
    data: { title: "网络实验" },
  });
  expect(created.ok()).toBeTruthy();
  const { id } = await created.json();
  const path = "/api/courses/" + id;
  const [{ code }] = await (
    await request.get("/api/courses", { headers: owner.headers })
  ).json();
  const joined = await request.post("/api/courses/join", {
    headers: member.headers,
    data: { code },
  });
  expect(joined.ok()).toBeTruthy();
  const upload = await request.post(path + "/notes", {
    headers: owner.headers,
    multipart: {
      file: {
        name: "transport.txt",
        mimeType: "text/plain",
        buffer: Buffer.from(
          [
            "TCP uses acknowledgements to support reliable delivery.",
            "UDP sends datagrams without a delivery guarantee.",
            "DNS maps domain names to IP addresses.",
            "HTTP defines requests and responses for web resources.",
            "Routers forward packets between networks.",
          ].join("\n"),
        ),
      },
    },
  });
  expect(upload.ok()).toBeTruthy();
  await expect
    .poll(async () => {
      const notes = await request.get(path + "/notes", {
        headers: owner.headers,
      });
      return (await notes.json())[0]?.state;
    })
    .toBe("READY");
  return { id, path, owner, member };
}
