import { expect, test } from "@playwright/test";
import { button, classroom } from "./classroom";

test("revoked membership clears cached chat and notes on the next protected request", async ({
  request,
  page,
}) => {
  const { owner, member, path } = await classroom(request);
  await member.login(page);
  await button(page, "课程问答").click();
  await page.getByLabel("问题").fill("TCP");
  await button(page, "提问").click();
  await expect(
    page.getByText(/TCP uses acknowledgements/).first(),
  ).toBeVisible();
  const removed = await request.delete(path + "/members/" + member.id, {
    headers: owner.headers,
  });
  expect(removed.ok()).toBeTruthy();
  await page.getByLabel("问题").fill("TCP");
  await button(page, "提问").click();
  await expect(page.getByText("从一门课开始")).toBeVisible({ timeout: 3000 });
  await expect(page.getByText(/TCP uses acknowledgements/)).toHaveCount(0);
  await expect(page.getByText("transport.txt")).toHaveCount(0);
  await expect(button(page, "网络实验")).toHaveCount(0);
});

test("returning to a cached tab rechecks access for a removed student", async ({
  request,
  page,
}) => {
  const { owner, member, path } = await classroom(request);
  await member.login(page);
  await button(page, "课程问答").click();
  await expect(page.getByLabel("问题")).toBeVisible();
  await button(page, "共享笔记").click();
  await expect(page.getByText("transport.txt")).toBeVisible();
  const removed = await request.delete(path + "/members/" + member.id, {
    headers: owner.headers,
  });
  expect(removed.ok()).toBeTruthy();
  await button(page, "课程问答").click();
  await expect(page.getByText("从一门课开始")).toBeVisible({ timeout: 3000 });
});
