import { expect, test } from "@playwright/test";
import { button, classroom } from "./classroom";

test("rename, transfer, cancel deletion, then revoke access for the entire course", async ({
  page,
  request,
  browser,
}) => {
  const { owner, member, path } = await classroom(request);
  const other = await browser.newPage({
    viewport: { width: 360, height: 800 },
  });
  await owner.login(page);
  await member.login(other);
  await expect(button(other, "课程管理")).toHaveCount(0);
  await button(page, "课程管理").click();
  const name = page.getByRole("dialog").getByLabel("课程名称");
  await name.fill("   ");
  await expect(button(page, "保存名称")).toBeDisabled();
  await name.fill("网络实验 II");
  await button(page, "保存名称").click();
  await expect(button(page, "网络实验 II")).toBeVisible();
  await button(page, "课程管理").click();
  await page.getByLabel("新所有者").selectOption({ label: member.name });
  page.once("dialog", (d) => d.dismiss());
  await button(page, "转让所有权").click();
  await expect(button(page, "转让所有权")).toBeEnabled();
  page.once("dialog", (d) => d.accept());
  await button(page, "转让所有权").click();
  await expect(button(page, "课程管理")).toHaveCount(0);
  await expect(button(page, "复制邀请码")).toHaveCount(0);
  await expect(button(page, "网络实验 II")).toBeVisible();
  await other.reload();
  await expect(button(other, "复制邀请码")).toBeVisible();
  await button(other, "课程管理").click();
  other.once("dialog", (d) => d.dismiss());
  await button(other, "删除课程").click();
  await expect(button(other, "删除课程")).toBeEnabled();
  expect(
    (await request.get(path + "/access", { headers: owner.headers })).status(),
  ).toBe(200);
  other.once("dialog", (d) => d.accept());
  await button(other, "删除课程").click();
  await expect(other.getByText("从一门课开始")).toBeVisible();
  await button(page, "学习统计").click();
  await expect(page.getByText("从一门课开始")).toBeVisible();
  expect(
    (
      await request.get(path.replace("/api/courses/", "/review/") + "/stats", {
        headers: owner.headers,
      })
    ).status(),
  ).toBe(403);
  await other.close();
});
