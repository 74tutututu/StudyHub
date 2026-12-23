import { test, expect } from "@playwright/test";

test("preview runs on a narrow screen without a backend", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 760 });
  await page.goto("/");
  await page.getByRole("button", { name: "林一 · 创建课程" }).click();
  await expect(page.getByText("模拟环境")).toBeVisible();
  await expect(page.getByText("第 01 章 · 网络分层.txt")).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.getByRole("button", { name: "数据库原理" }).click();
  await expect(page.getByText(/还没有笔记/)).toBeVisible();
  await expect(page.getByText("第 01 章 · 网络分层.txt")).toHaveCount(0);
});

test("a damaged session is discarded without breaking login", async ({
  page,
}) => {
  await page.addInitScript(() => sessionStorage.setItem("studyhub-demo", "{"));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "选择演示账号" })).toBeVisible(
    { timeout: 3000 },
  );
  expect(
    await page.evaluate(() => sessionStorage.getItem("studyhub-demo")),
  ).toBeNull();
});

test("an invalid code is announced inside the join dialog", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "陈雨 · 加入课程" }).click();
  await page.getByRole("button", { name: "加入课程", exact: true }).click();
  const modal = page.getByRole("dialog");
  await modal.getByLabel("邀请码").fill("bad");
  await modal.getByRole("button", { name: "确认加入" }).click();
  await expect(modal.getByRole("alert")).toHaveText("邀请码无效", {
    timeout: 3000,
  });
  await modal.getByLabel("邀请码").fill("net-2026");
  await expect(modal.getByRole("alert")).toHaveCount(0);
});

test("leaving a paper requires confirmation, cancellation keeps the answers", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "林一 · 创建课程" }).click();
  await page.getByRole("button", { name: "计算机网络" }).click();
  await page.getByRole("button", { name: "模拟考试" }).click();
  await page.getByLabel("复习主题").fill("TCP");
  await page.getByRole("button", { name: "生成试卷" }).click();
  const first = page.getByRole("radio").first();
  await first.check();
  const other = page.getByRole("button", { name: "数据库原理" });
  page.once("dialog", (d) => d.dismiss());
  await other.click();
  await expect(first).toBeChecked({ timeout: 2000 });
  page.once("dialog", (d) => d.accept());
  await other.click();
  await expect(page.getByRole("heading", { name: "数据库原理" })).toBeVisible();
});
