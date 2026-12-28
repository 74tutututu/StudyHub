<script setup lang="ts">
import { computed, ref } from "vue";
import { Settings2, Trash2, X } from "lucide-vue-next";
import { ElMessage } from "element-plus";
import { api, courses, forgetCourse, messageOf, type Course } from "../api";

type Member = { id: number; name: string };
const props = defineProps<{ course: Course }>();
const path = "/api/courses/" + props.course.id;
const modal = ref<HTMLDialogElement>();
const title = ref("");
const members = ref<Member[]>([]);
const student = ref<number>();
const target = computed(() =>
  members.value.find((m) => m.id === student.value),
);
const busy = ref(false);
const loading = ref(false);
const problem = ref("");

async function open() {
  title.value = props.course.title;
  student.value = undefined;
  problem.value = "";
  modal.value?.showModal();
  if (loading.value) return;
  members.value = [];
  loading.value = true;
  try {
    const rows: Member[] = await api(path + "/members");
    members.value = rows.filter((m) => m.id !== props.course.owner);
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    loading.value = false;
  }
}

async function save(action: "rename" | "transfer" | "delete") {
  if (busy.value) return;
  const course = props.course;
  const name = title.value.trim();
  const next = target.value;
  if (action === "rename" && (!name || name === course.title)) return;
  if (
    action === "transfer" &&
    (!next ||
      !window.confirm(
        `确认将「${course.title}」转让给 ${next.name}？你将成为普通成员，原邀请码会失效。`,
      ))
  )
    return;
  if (
    action === "delete" &&
    !window.confirm(
      `确认删除「${course.title}」？所有成员都将失去访问权限，邀请码立即失效。此操作无法在页面撤销。`,
    )
  )
    return;
  busy.value = true;
  problem.value = "";
  try {
    const current = courses.value.find((c) => c.id === course.id);
    if (action === "delete") {
      await api(path, undefined, "DELETE");
      forgetCourse(course.id);
      ElMessage.success("课程已删除");
    } else if (action === "transfer" && next) {
      await api(path + "/owner", { student: next.id }, "PUT");
      if (current) Object.assign(current, { owner: next.id, code: null });
      ElMessage.success("已转让给 " + next.name + "，你仍是课程成员");
    } else {
      await api(path, { title: name }, "PATCH");
      if (current) current.title = name;
      ElMessage.success("课程名称已更新");
    }
    modal.value?.close();
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <button class="settings" @click="open"><Settings2 />课程管理</button>
  <dialog
    ref="modal"
    aria-labelledby="settings-title"
    @cancel="busy && $event.preventDefault()"
  >
    <div class="row">
      <h3 id="settings-title">课程管理</h3>
      <button
        class="quiet"
        aria-label="关闭课程管理"
        :disabled="busy"
        @click="modal?.close()"
      >
        <X />
      </button>
    </div>
    <p v-if="problem" role="alert">{{ problem }}</p>
    <form @submit.prevent="save('rename')">
      <label
        >课程名称<input
          v-model="title"
          maxlength="100"
          required
          :disabled="busy"
      /></label>
      <button
        class="primary"
        :disabled="busy || !title.trim() || title.trim() === course.title"
      >
        保存名称
      </button>
    </form>
    <section>
      <h4>转让课程</h4>
      <p v-if="loading" class="hint" role="status">正在读取成员…</p>
      <template v-else-if="members.length">
        <p class="hint">
          转让后你仍是普通成员，可在「课程成员」中退出。新所有者将获得新邀请码。
        </p>
        <select v-model="student" :disabled="busy" aria-label="新所有者">
          <option :value="undefined" disabled>选择课程成员</option>
          <option v-for="member in members" :key="member.id" :value="member.id">
            {{ member.name }}
          </option>
        </select>
        <button
          class="transfer"
          :disabled="busy || !target"
          @click="save('transfer')"
        >
          转让所有权
        </button>
      </template>
      <p v-else class="hint">暂无可接收课程的其他成员，请先邀请同学加入。</p>
    </section>
    <section>
      <h4>删除课程</h4>
      <p class="hint">
        所有成员将无法访问本课。历史资料保留，页面不提供恢复入口。
      </p>
      <button class="danger" :disabled="busy" @click="save('delete')">
        <Trash2 />删除课程
      </button>
    </section>
  </dialog>
</template>
<style scoped>
.settings {
  padding: 6px 10px;
  font-size: 14px;
  color: var(--accent);
  background: #ffffffbd;
  gap: 6px;
}
.settings:hover {
  background: white;
}
.settings svg {
  width: 16px;
  height: 16px;
}
section {
  margin-top: 20px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}
h4 {
  margin: 0;
}
select {
  padding: 10px;
  font: inherit;
  color: inherit;
  background: white;
  border-radius: 10px;
  border: 1px solid #dae0ed;
  width: 100%;
  margin-bottom: 12px;
}
.transfer,
.danger {
  width: 100%;
}
.transfer {
  color: var(--accent);
  background: #edf0ff;
}
.danger {
  color: #a63825;
  background: #fff0eb;
}
.danger:hover {
  background: #ffe2db;
}
</style>
