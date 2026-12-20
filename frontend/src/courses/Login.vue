<script setup lang="ts">
import { ref } from "vue";
import { ArrowRight, BookOpen, UserRound, LockKeyhole } from "lucide-vue-next";
import Books from "../Books.vue";
import { api, error, user } from "../api";
const name = ref(""),
  password = ref(""),
  register = ref(false),
  busy = ref(false);
async function submit() {
  busy.value = true;
  try {
    user.value = await api(
      "/api/auth/" + (register.value ? "register" : "login"),
      { name: name.value, password: password.value },
    );
    sessionStorage.setItem("user", JSON.stringify(user.value));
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
    <form @submit.prevent="submit">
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
