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
