<script setup lang="ts">
import { computed, ref } from "vue";
import {
  Copy,
  Files,
  MessagesSquare,
  ListChecks,
  BookmarkCheck,
  ChartColumn,
} from "lucide-vue-next";
import { ElMessage } from "element-plus";
import { api, error, user, type Course } from "../api";
import Books from "../Books.vue";
import CourseSettings from "./CourseSettings.vue";
import CourseMembers from "./CourseMembers.vue";
import NoteList from "../notes/NoteList.vue";
import CourseChat from "../review/CourseChat.vue";
import ExamPanel from "../review/ExamPanel.vue";
import StudyProgress from "../review/StudyProgress.vue";
import "../review/review.css";

const props = defineProps<{ course: Course }>();
const tabs = [
  { name: "共享笔记", icon: Files },
  { name: "课程问答", icon: MessagesSquare },
  { name: "模拟考试", icon: ListChecks },
  { name: "错题本", icon: BookmarkCheck },
  { name: "学习统计", icon: ChartColumn },
] as const;
const active = ref<string>("共享笔记");
let navigation = 0;
async function selectTab(name: string) {
  const current = ++navigation;
  try {
    await api("/api/courses/" + props.course.id + "/access");
    if (current === navigation) active.value = name;
  } catch (e) {
    if (current === navigation) error(e);
  }
}
const exam = ref<InstanceType<typeof ExamPanel>>();
const pending = computed(() => !!exam.value?.pending);
defineExpose({ pending });
const revision = ref(0);
function retry() {
  if (!exam.value || exam.value.pending) return;
  active.value = "模拟考试";
  exam.value.start(true);
}
async function copy(code: string) {
  try {
    await navigator.clipboard.writeText(code);
    ElMessage.success("邀请码已复制");
  } catch {
    ElMessage.info("请选择并复制邀请码");
  }
}
</script>
<template>
  <section class="workspace">
    <div class="banner">
      <small>COURSE SPACE</small>
      <h2>{{ course.title }}</h2>
      <div class="course-info">
        <div v-if="course.code" class="invite">
          邀请码 <strong>{{ course.code }}</strong>
          <button
            aria-label="复制邀请码"
            class="quiet"
            @click="copy(course.code)"
          >
            <Copy />
          </button>
        </div>
        <CourseMembers :course="course" />
        <CourseSettings v-if="course.owner === user?.id" :course="course" />
      </div>
      <Books />
    </div>
    <div class="panel">
      <nav aria-label="课程功能" class="tabs">
        <button
          v-for="tab in tabs"
          :key="tab.name"
          :aria-current="active === tab.name ? 'page' : undefined"
          @click="selectTab(tab.name)"
        >
          <component :is="tab.icon" />{{ tab.name }}
        </button>
      </nav>
      <NoteList v-show="active === '共享笔记'" :course="course" />
      <KeepAlive>
        <CourseChat v-if="active === '课程问答'" :course="course.id" />
      </KeepAlive>
      <ExamPanel
        ref="exam"
        v-show="active === '模拟考试'"
        :course="course.id"
        @graded="revision++"
      />
      <StudyProgress
        v-if="['错题本', '学习统计'].includes(active)"
        :key="active + revision"
        :course="course.id"
        :wrong-only="active === '错题本'"
        :pending="pending"
        @retry="retry"
      />
    </div>
  </section>
</template>
