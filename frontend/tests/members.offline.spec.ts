import { expect, test } from "@playwright/test";
import { button, classroom } from "./classroom";

test("owners can inspect ready uploads and confirm a removal", async ({
  page,
  request,
}) => {
  const { owner, member, path } = await classroom(request);
  await owner.login(page);
  await expect(button(page, "课程成员")).toBeVisible({ timeout: 3000 });
  await button(page, "课程成员").click();
  const modal = page.getByRole("dialog");
  await expect(modal.getByText("1 份可检索笔记")).toBeVisible();
  await expect(modal.getByText("0 份可检索笔记")).toBeVisible();
  await expect(button(page, "退出课程")).toHaveCount(0);
  await expect(button(page, "移除 " + owner.name)).toHaveCount(0);
  const remove = button(page, "移除 " + member.name);
  page.once("dialog", (d) => d.dismiss());
  await remove.click();
  await expect(remove).toBeEnabled();
  page.once("dialog", (d) => d.accept());
  await remove.click();
  await expect(remove).toHaveCount(0);
  expect(
    (await request.get(path + "/access", { headers: member.headers })).status(),
  ).toBe(403);
  await expect(modal.getByText("1 份可检索笔记")).toBeVisible();
});

test("students may leave but cannot remove classmates", async ({
  page,
  request,
}) => {
  const { member, path } = await classroom(request);
  await member.login(page);
  await expect(button(page, "课程成员")).toBeVisible({ timeout: 3000 });
  await button(page, "课程成员").click();
  await expect(page.getByRole("button", { name: /^移除 / })).toHaveCount(0);
  page.once("dialog", (d) => d.accept());
  await button(page, "退出课程").click();
  await expect(page.getByText("从一门课开始")).toBeVisible();
  expect(
    (
      await request.get(path + "/members", { headers: member.headers })
    ).status(),
  ).toBe(403);
});
