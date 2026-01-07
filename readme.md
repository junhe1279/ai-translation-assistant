# 程序运行说明：

- 后端（FastAPI + LangChain + DeepSeek）：

  ```powershell
  cd backend
  pip install -r requirements.txt
  $env:DEEPSEEK_API_KEY="你的DeepSeekKey"
  $env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
  $env:DEEPSEEK_MODEL="deepseek-chat"
  python main.py
  ```

  默认接口：http://localhost:8000/translate

   

- 前端（Flutter）：

```powershell
cd fronted_flutter 
flutter create .
flutter run -d chrome
```



# 开发过程说明

先搭建 FastAPI 服务并定义 /translate 接口与请求/响应模型，用 LangChain 调用 DeepSeek 并强制输出结构化 JSON，再做解析与关键词清洗保证稳定返回。

随后补充 CORS 以便前端访问，并整理依赖。

前端用 Flutter 实现输入、按钮、结果展示的最小闭环，加入轻量视觉样式与加载状态，最后补齐平台工程以支持桌面或 Web 运行。

