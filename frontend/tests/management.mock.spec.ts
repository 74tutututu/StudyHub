import { expect, test } from "@playwright/test";
import { button } from "./classroom";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await button(page, "林一 · 创建课程").click();
  await button(page, "计算机网络").click();
  await expect(button(page, "复制邀请码")).toBeVisible();
  await page.route("**/api/courses/2/members", (route) =>
    route.fulfill({
      json: [
        { id: 1, name: "林一", uploads: 3 },
        { id: 2, name: "陈雨", uploads: 0 },
      ],
    }),
  );

  // Another window transferred this course. /access still succeeds. The
  // unrelated first page must not replace the selection or other course data.
  await page.route(/\/api\/courses\?page=\d+$/, (route) => {
    const index = new URL(route.request().url()).searchParams.get("page");
    const rows = Array.from({ length: 50 }, (_, i) => ({
      id: i + 3,
      title: "其他课程 " + i,
      owner: 2,
    }));
    rows[0] = { id: 1, title: "数据库原理", owner: 2 };
    return route.fulfill({
      json: index === "0" ? rows : [{ id: 2, title: "计算机网络", owner: 2 }],
    });
  });
});

test("a rejected rename drops stale owner controls without losing answers", async ({
  page,
}) => {
  await button(page, "模拟考试").click();
  await page.getByLabel("复习主题").fill("TCP");
  await button(page, "生成试卷").click();
  const answer = page.getByRole("radio").first();
  await answer.check();
  await button(page, "课程管理").click();
  await page.getByRole("dialog").getByLabel("课程名称").fill("新名称");
  await page.route("**/api/courses/2", (route) =>
    route.fulfill({ status: 403, json: { message: "仅课程所有者可操作" } }),
  );
  await button(page, "保存名称").click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(button(page, "课程管理")).toHaveCount(0);
  await expect(button(page, "复制邀请码")).toHaveCount(0);
  await expect(page.getByText("net-2026")).toHaveCount(0);
  await expect(answer).toBeChecked();
  await button(page, "共享笔记").click();
  await expect(page.getByText("第 01 章 · 网络分层.txt")).toBeVisible();
  await button(page, "模拟考试").click();
  await expect(answer).toBeChecked();
});

test("a rejected removal updates the open member list and permits leaving only this course", async ({
  page,
}) => {
  await button(page, "课程成员").click();
  await page.route("**/api/courses/2/members/2", (route) =>
    route.fulfill({ status: 403, json: { message: "不可移除" } }),
  );
  page.once("dialog", (dialog) => dialog.accept());
  await button(page, "移除 陈雨").click();
  const members = page.getByRole("dialog");
  await expect(members.getByRole("button", { name: /移除/ })).toHaveCount(0);
  await expect(
    members.locator(".member").filter({ hasText: "陈雨" }),
  ).toContainText("所有者");
  await page.route("**/api/courses/2/members/1", (route) =>
    route.fulfill({ status: 204 }),
  );
  page.once("dialog", (dialog) => dialog.accept());
  await button(page, "退出课程").click();
  await expect(button(page, "计算机网络")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "数据库原理" })).toBeVisible();
  await expect(button(page, "课程管理")).toBeVisible();
  await expect(page.getByText("db-2026")).toBeVisible();
});
