<script setup lang="ts">
import { ref } from "vue";
import { Users, X } from "lucide-vue-next";
import { api, forgetCourse, messageOf, user, type Course } from "../api";

type Member = { id: number; name: string; uploads: number };
const props = defineProps<{ course: Course }>();
const path = "/api/courses/" + props.course.id + "/members";
const modal = ref<HTMLDialogElement>();
const members = ref<Member[]>([]);
const loading = ref(false);
const removing = ref(false);
const problem = ref("");

async function open() {
  modal.value?.showModal();
  if (loading.value) return;
  loading.value = true;
  problem.value = "";
  members.value = [];
  try {
    members.value = await api(path);
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    loading.value = false;
  }
}

async function remove(member: Member) {
  const leaving = member.id === user.value?.id;
  const question = leaving
    ? "确认退出「" + props.course.title + "」？退出后将无法访问本课资料。"
    : "确认将 " + member.name + " 移出课程？";
  if (removing.value || !window.confirm(question)) return;
  removing.value = true;
  problem.value = "";
  try {
    await api(path + "/" + member.id, undefined, "DELETE");
    if (leaving) forgetCourse(props.course.id);
    else members.value = members.value.filter((m) => m.id !== member.id);
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    removing.value = false;
  }
}
</script>
<template>
  <button class="members" @click="open"><Users />课程成员</button>
  <dialog
    ref="modal"
    aria-labelledby="members-title"
    @cancel="removing && $event.preventDefault()"
  >
    <div class="row">
      <h3 id="members-title">
        课程成员
        <span v-if="members.length" class="count">{{ members.length }}</span>
      </h3>
      <button
        class="quiet"
        aria-label="关闭成员列表"
        :disabled="removing"
        @click="modal?.close()"
      >
        <X />
      </button>
    </div>
    <p v-if="loading" role="status">正在读取成员…</p>
    <p v-if="problem" role="alert">{{ problem }}</p>
    <div class="member" v-for="member in members" :key="member.id">
      <div>
        <b>{{ member.name }}</b>
        <span v-if="member.id === course.owner" class="count">创建者</span>
        <div class="hint">{{ member.uploads }} 份可检索笔记</div>
      </div>
      <button
        v-if="member.id !== course.owner && course.owner === user?.id"
        :disabled="removing"
        :aria-label="'移除 ' + member.name"
        @click="remove(member)"
      >
        移除
      </button>
      <button
        v-else-if="member.id !== course.owner && member.id === user?.id"
        :disabled="removing"
        @click="remove(member)"
      >
        退出课程
      </button>
    </div>
  </dialog>
</template>
<style scoped>
.members {
  padding: 6px 10px;
  font-size: 14px;
  color: var(--accent);
  background: #ffffffbd;
  gap: 6px;
}
.members:hover {
  background: white;
}
.members svg {
  width: 16px;
  height: 16px;
}
.member {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid var(--line);
  overflow-wrap: anywhere;
}
.member button {
  flex: none;
  font-size: 14px;
  color: #a63825;
  background: #fff0eb;
}
.member .hint {
  margin-top: 4px;
}
.count {
  margin-left: 6px;
}
</style>
