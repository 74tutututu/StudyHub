<script setup lang="ts">
import { ref, watch } from "vue";
import { BookOpen, LogOut, Plus, Users, Library } from "lucide-vue-next";
import { api, user, logout, error, type Course } from "./api";
import Login from "./courses/Login.vue";
import Workspace from "./courses/Workspace.vue";

const courses = ref<Course[]>([]);
const selected = ref<Course>();
const title = ref(""),
  code = ref(""),
  busy = ref(false);
async function refresh(id?: number) {
  const rows: Course[] = [];
  for (let page = 0; ; page++) {
    const batch: Course[] = await api("/api/courses?page=" + page);
    rows.push(...batch);
    if (batch.length < 50) break;
  }
  courses.value = rows;
  selected.value = rows.find((c) => c.id === id) ?? rows[0];
}
watch(
  user,
  (u) => {
    if (u) refresh().catch(error);
  },
  { immediate: true },
);
async function save(join: boolean) {
  busy.value = true;
  try {
    const result = join
      ? await api("/api/courses/join", { code: code.value })
      : await api("/api/courses", { title: title.value });
    await refresh(result.id);
    title.value = code.value = "";
  } catch (e) {
    error(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <Login v-if="!user" />
  <main v-else class="shell">
    <header>
      <div class="brand"><BookOpen /> StudyHub</div>
      <span>{{ user.name }}</span
      ><button @click="logout"><LogOut />退出</button>
    </header>
    <div class="grid">
      <aside>
        <h3><Library />我的课程</h3>
        <button
          v-for="course in courses"
          :key="course.id"
          :class="{ active: selected?.id === course.id }"
          @click="selected = course"
        >
          {{ course.title }}
        </button>
        <form @submit.prevent="save(false)">
          <input
            v-model.trim="title"
            required
            placeholder="新课程名称"
            aria-label="课程名称"
            maxlength="100"
          />
          <button class="primary" :disabled="busy || !title">
            <Plus />创建课程
          </button>
        </form>
        <form @submit.prevent="save(true)">
          <input
            v-model.trim="code"
            required
            placeholder="输入邀请码"
            aria-label="邀请码"
          />
          <button :disabled="busy || !code"><Users />加入课程</button>
        </form>
      </aside>
      <Workspace v-if="selected" :key="selected.id" :course="selected" />
      <section v-else>
        <h2>从一门课开始</h2>
        <p>创建课程并把邀请码发给同学，或使用已有的邀请码加入。</p>
      </section>
    </div>
  </main>
</template>
