<script setup lang="ts">
import { ref } from "vue";
import { ArrowRight, BookOpen, UserRound, LockKeyhole } from "lucide-vue-next";
import Books from "../Books.vue";
import { api, error, mockMode, sessionKey, user } from "../api";
const name = ref(""),
  password = ref(""),
  register = ref(false),
  busy = ref(false);
async function submit(demoName?: string) {
  if (busy.value) return;
  busy.value = true;
  try {
    if (!demoName && !/^[\p{L}0-9_-]{2,32}$/u.test(name.value))
      throw Error("用户名限 2–32 个字母、汉字、数字、下划线或短横线");
    if (
      !demoName &&
      (!password.value.trim() ||
        new TextEncoder().encode(password.value).length > 72)
    )
      throw Error("密码不能为空或超过 72 字节");
    user.value = await api(
      "/api/auth/" + (register.value ? "register" : "login"),
      demoName
        ? { name: demoName }
        : { name: name.value, password: password.value },
    );
    sessionStorage.setItem(sessionKey, JSON.stringify(user.value));
  } catch (e) {
    error(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="login">
    <section class="cover">
      <div class="brand"><BookOpen />StudyHub</div>
      <div class="pitch">
        <small>STUDY TOGETHER</small>
        <h1>一起记笔记，<br />一起过期末。</h1>
        <p>共享课程资料，从提问到练习，和同学一起复习。</p>
        <Books />
      </div>
      <small>STUDYHUB　 /　 CST3492</small>
    </section>
    <form v-if="mockMode" @submit.prevent>
      <small>模拟环境</small>
      <h2>选择演示账号</h2>
      <p>两个账号共享本次演示的数据。重启模拟服务后，课程和文件会重置。</p>
      <button
        v-for="student in ['林一', '陈雨']"
        :key="student"
        type="button"
        class="demo-account"
        :disabled="busy"
        @click="submit(student)"
      >
        <UserRound />{{ student }} ·
        {{ student === "林一" ? "创建课程" : "加入课程" }}
        <ArrowRight />
      </button>
    </form>
    <form v-else @submit.prevent="submit()">
      <h2>{{ register ? "创建学习账号" : "欢迎回来" }}</h2>
      <p>
        {{
          register
            ? "用一个新账号加入课程自习室。"
            : "登录 StudyHub，继续上次的学习。"
        }}
      </p>
      <label
        >用户名<span class="field"
          ><UserRound /><input
            required
            v-model.trim="name"
            minlength="2"
            maxlength="32"
            placeholder="2–32 个字符"
            autocomplete="username" /></span
      ></label>
      <label
        >密码<span class="field"
          ><LockKeyhole /><input
            required
            type="password"
            v-model="password"
            minlength="8"
            placeholder="至少 8 个字符"
            :autocomplete="
              register ? 'new-password' : 'current-password'
            " /></span
      ></label>
      <button class="primary" :disabled="busy">
        {{ register ? "注册并进入" : "登录" }}<ArrowRight />
      </button>
      <p class="switch">
        {{ register ? "已有账号？" : "还没有账号？"
        }}<button type="button" class="link" @click="register = !register">
          {{ register ? "返回登录" : "立即注册" }}
        </button>
      </p>
    </form>
  </main>
</template>

<style scoped>
.demo-account {
  width: 100%;
  margin-top: 16px;
  padding: 16px;
}
.demo-account svg:last-child {
  margin-left: auto;
}
</style>
