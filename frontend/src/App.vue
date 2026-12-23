<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
  BookOpen,
  LogOut,
  Plus,
  Users,
  Library,
  BookMarked,
  X,
} from "lucide-vue-next";
import {
  api,
  user,
  courses,
  logout,
  error,
  messageOf,
  mockMode,
  type Course,
} from "./api";
import Login from "./courses/Login.vue";
import Workspace from "./courses/Workspace.vue";

const selectedId = ref<number>();
const selected = computed(
  () =>
    courses.value.find((c) => c.id === selectedId.value) ?? courses.value[0],
);
const entry = ref<HTMLDialogElement>();
const workspace = ref<InstanceType<typeof Workspace>>();
const entryError = ref("");
function canLeave() {
  return (
    !workspace.value?.pending ||
    window.confirm("当前考试尚未完成，离开后将丢失本页作答。确认离开？")
  );
}
function selectCourse(id: number) {
  if (selected.value?.id !== id && canLeave()) selectedId.value = id;
}
const joining = ref(false);
const value = ref("");
const loading = ref(false);
const busy = ref(false);
const failed = ref(false);

async function refresh(id?: number) {
  loading.value = true;
  failed.value = false;
  try {
    const rows: Course[] = [];
    for (let page = 0; ; page++) {
      const batch: Course[] = await api("/api/courses?page=" + page);
      rows.push(...batch);
      if (batch.length < 50) break;
    }
    courses.value = rows;
    selectedId.value = id;
  } catch (e) {
    failed.value = true;
    error(e);
  } finally {
    loading.value = false;
  }
}
watch(
  user,
  (u) => {
    if (u) refresh();
  },
  { immediate: true },
);

function open(join: boolean) {
  entryError.value = "";
  joining.value = join;
  value.value = "";
  entry.value?.showModal();
}
async function save() {
  if (!value.value || busy.value || !canLeave()) return;
  busy.value = true;
  entryError.value = "";
  try {
    const result = joining.value
      ? await api("/api/courses/join", { code: value.value })
      : await api("/api/courses", { title: value.value });
    entry.value?.close();
    await refresh(result.id);
  } catch (e) {
    entryError.value = messageOf(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <Login v-if="!user" />
  <template v-else>
    <header class="top">
      <div class="shell">
        <div class="brand"><BookOpen />StudyHub</div>
        <span v-if="mockMode" class="demo">模拟环境</span>
        <span class="account">{{ user.name }}</span>
        <button
          class="quiet"
          aria-label="退出登录"
          title="退出登录"
          @click="canLeave() && logout()"
        >
          <LogOut />
        </button>
      </div>
    </header>
    <main class="shell grid">
      <aside class="panel">
        <h3><Library />我的课程</h3>
        <nav class="courses" aria-label="我的课程">
          <button
            v-for="course in courses"
            :key="course.id"
            :aria-current="selected?.id === course.id ? 'page' : undefined"
            @click="selectCourse(course.id)"
          >
            <BookMarked />{{ course.title }}
          </button>
        </nav>
        <div class="actions">
          <button :disabled="busy || loading" @click="open(false)">
            <Plus />创建课程
          </button>
          <button :disabled="busy || loading" @click="open(true)">
            <Users />加入课程
          </button>
        </div>
      </aside>
      <div v-if="failed" class="panel empty">
        <p>课程加载失败</p>
        <button @click="refresh(selected?.id)">重试</button>
      </div>
      <Workspace
        ref="workspace"
        v-else-if="selected"
        :key="selected.id"
        :course="selected"
      />
      <div v-else class="panel empty">
        <template v-if="loading">正在加载课程…</template>
        <template v-else>
          <h2>从一门课开始</h2>
          <p>创建课程并把邀请码发给同学，或使用已有的邀请码加入。</p>
        </template>
      </div>
    </main>
    <dialog
      ref="entry"
      aria-labelledby="entry-title"
      @cancel="busy && $event.preventDefault()"
    >
      <form @submit.prevent="save">
        <div class="row">
          <h3 id="entry-title">{{ joining ? "加入课程" : "创建课程" }}</h3>
          <button
            type="button"
            class="quiet"
            :disabled="busy"
            aria-label="关闭"
            @click="entry?.close()"
          >
            <X />
          </button>
        </div>
        <label
          >{{ joining ? "邀请码" : "课程名称" }}
          <input
            v-model.trim="value"
            :disabled="busy"
            @input="entryError = ''"
            autofocus
            required
            maxlength="100"
            :placeholder="
              joining ? '输入课程创建者分享的邀请码' : '例如：计算机网络'
            "
          />
        </label>
        <p role="alert" v-if="entryError">{{ entryError }}</p>
        <button class="primary" :disabled="busy || !value">
          {{ busy ? "请稍候…" : joining ? "确认加入" : "确认创建" }}
        </button>
      </form>
    </dialog>
  </template>
</template>
