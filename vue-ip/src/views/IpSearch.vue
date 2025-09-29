<template>
  <div style="padding: 20px;">
    <h2>IP 查询</h2>
    <el-input
      v-model="inputIp"
      placeholder="请输入要查询的 IP"
      style="width: 300px; margin-right: 10px;"
    />
    <el-button type="primary" @click="searchIp">查询</el-button>

    <el-divider></el-divider>

    <div v-if="loading">查询中...</div>

    <div v-if="result" style="margin-top: 20px;">
      <h3>查询结果：</h3>
      <pre>{{ resultDisplay }}</pre>
    </div>

    <div v-if="error" style="color: red; margin-top: 20px;">
      {{ error }}
    </div>
  </div>
</template>

<script>
import axios from 'axios';

export default {
  name: "IpSearch",
  data() {
    return {
      inputIp: '',
      result: null,
      error: null,
      loading: false
    };
  },
  computed: {
    resultDisplay() {
      // 美化 JSON 显示
      return JSON.stringify(this.result, null, 2);
    }
  },
  methods: {
    async searchIp() {
      if (!this.inputIp) {
        this.error = "请输入 IP 地址";
        return;
      }
      this.error = null;
      this.result = null;
      this.loading = true;

      try {
        // 改为 Flask API 的实际路由
        const response = await axios.get('http://127.0.0.1:5001/api/ip_lookup', {
          params: { ip: this.inputIp }
        });
        this.result = response.data;
      } catch (err) {
        this.error = err.response?.data?.error || err.message || "查询失败";
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>

<style scoped>
pre {
  background-color: #f5f5f5;
  padding: 10px;
  border-radius: 5px;
  overflow-x: auto;
}
</style>



