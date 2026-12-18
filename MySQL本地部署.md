# 本机 MySQL 使用说明

> 登录更新：网页和业务接口已启用 [JWT 登录与用户隔离](JWT权限隔离.md)。旧示例调用业务接口时需添加 Authorization Bearer 请求头，订单练习请使用授权账号。

项目使用 Windows MySQL Community 8.4.13 独立实例，数据保存在 D:\deepseekai\dain\support-mysql\data。只监听 127.0.0.1:13306，不依赖 Docker，不注册开机服务。原 MySQL 实例不受影响。

- 双击 start_local.cmd 启动数据库、后端和网页。浏览器打开 http://127.0.0.1:8501 。
- http://127.0.0.1:8080/ready 返回 backend 为 mysql，order_count 为 99441。
- 双击 stop_local.cmd 关闭应用和独立 MySQL。scripts/stop_demo.cmd 仅停止应用。
- 双击 mysql_local.cmd 打开 SQL 客户端，按提示输入项目 .env 内 MYSQL_PASSWORD 的值。也可在图形客户端使用 127.0.0.1、13306、ecommerce_support、support_app。应用账户可以查库、向两张工单表新增记录。管理配置位于上一级受限目录 support-mysql/admin.cnf。不要分享 .env 或数据库目录。

## 练习

在客服页面输入“查询订单 OL099422，手机号后四位 3623”，结果应为运输中。改成 0000 会触发身份校验失败。“订单 ORD1002 能退款吗？手机号后四位 8821”返回可以申请。尾号是由匿名 ID 派生的演示数据。

~~~sql
SELECT VERSION(), @@port, DATABASE();
SELECT COUNT(*) FROM olist_orders;
SELECT COUNT(*) FROM olist_order_items;
SELECT order_alias, status_zh FROM olist_orders WHERE order_alias='OL099422';
SHOW INDEX FROM olist_orders;
~~~

## 数据来源与边界

[Kaggle Olist 匿名公开数据](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) 经 scripts/import_olist.py 生成 data/olist_support.db，再用 scripts/migrate_sqlite_to_mysql.py 导入独立实例。已核验 99,441 个唯一订单、112,650 条明细、0 条孤儿明细。3 条 ORD 演示订单保存在独立的 orders 表中。导入前原演示库工单数为 0。请勿使用 --force 重建业务表以免覆盖数据。

BUSINESS_DATABASE_TYPE=mysql 控制订单、退款和工单，DATABASE_TYPE=sqlite 继续存储 LangGraph 会话检查点。当前使用 Mock 客服，未接入 Qwen。MySQL 可用性与接口查询已经实测，未执行真实工单写入和并发压测。
