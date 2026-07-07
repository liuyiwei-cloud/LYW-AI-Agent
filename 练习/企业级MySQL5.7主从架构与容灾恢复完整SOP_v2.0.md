# 🚀 企业级 MySQL 5.7 主从架构与容灾恢复完整 SOP (v2.0)

> **文档目标**：规范 MySQL 5.7.44 环境的从零搭建、数据模拟、调优及灾难恢复的标准作业流程。

---

## 📋 环境信息

| 角色 | IP 地址 | 说明 |
|:---|:---|:---|
| 数据库版本 | — | MySQL 5.7.44-log（社区版） |
| 主库 (Master) | `172.16.2.19` | 读写节点，Binlog 源头 |
| 从库 (Slave) | `172.16.2.69` | 只读节点，GTID 自动同步 |
| 核心业务库表 | — | `school_db` → `user_info` |

---

## 阶段一：MySQL 基础安装与初始化（主从双节点执行）

> 💡 **提示**：以下操作需要在 `172.16.2.19` 和 `172.16.2.69` 两台机器上分别执行。

### 1.1 下载与安装 MySQL 5.7

清除系统自带的 MariaDB 冲突，并安装 MySQL。

```bash
# 卸载冲突依赖
yum remove -y mariadb-libs

# 配置 MySQL 5.7 Yum 源并安装
rpm -Uvh https://dev.mysql.com/get/mysql80-community-release-el7-3.noarch.rpm
yum-config-manager --disable mysql80-community
yum-config-manager --enable mysql57-community
yum install -y mysql-community-server
```

### 1.2 启动服务与初始密码修改

```bash
# 启动 MySQL 服务并设置开机自启
systemctl start mysqld
systemctl enable mysqld

# 获取系统自动生成的初始随机密码
grep 'temporary password' /var/log/mysqld.log

# 使用初始密码登录，并修改为符合企业安全策略的强密码
mysql -u root -p
```

```sql
ALTER USER 'root'@'localhost' IDENTIFIED BY 'YourStrongPassword123!';
FLUSH PRIVILEGES;
```

---

## 阶段二：主从复制架构搭建（Replication）

### 2.1 主库配置（172.16.2.19）

编辑 MySQL 配置文件 `/etc/my.cnf`，开启 Binlog 并设置唯一 Server ID。

```ini
[mysqld]
server-id=1
log-bin=/data/mysql/logs/mysql-bin
binlog-format=ROW
gtid_mode=ON
enforce_gtid_consistency=ON
```

重启主库后，创建专门用于同步的账号，并赋予同步权限：

```bash
systemctl restart mysqld
```

```sql
-- 登录 MySQL 执行
CREATE USER 'repl_user'@'172.16.2.69' IDENTIFIED BY 'ReplPassword123!';
GRANT REPLICATION SLAVE ON *.* TO 'repl_user'@'172.16.2.69';
FLUSH PRIVILEGES;

-- 记录当前主库的 Binlog 位置（用于配置从库）
SHOW MASTER STATUS;
```

### 2.2 从库配置（172.16.2.69）

编辑从库配置文件 `/etc/my.cnf`：

```ini
[mysqld]
server-id=2
gtid_mode=ON
enforce_gtid_consistency=ON
read_only=1  # 设置从库为只读，防止误写入
```

重启从库，连接主库并开启同步：

```bash
systemctl restart mysqld
```

```sql
-- 登录 MySQL 执行同步配置（开启自动寻找 GTID）
CHANGE MASTER TO 
    MASTER_HOST='172.16.2.19',
    MASTER_USER='repl_user',
    MASTER_PASSWORD='ReplPassword123!',
    MASTER_AUTO_POSITION=1;

START SLAVE;

-- 检查同步状态
SHOW SLAVE STATUS \G
```

> ✅ **预期结果**：`Slave_IO_Running: Yes` 且 `Slave_SQL_Running: Yes`。

---

## 阶段三：业务库表构建与远程授权

> **目标**：在主库创建业务结构，并允许测试机运行自动化脚本。

### 3.1 创建数据库与表结构

在主库执行：

```sql
CREATE DATABASE IF NOT EXISTS school_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE school_db;

CREATE TABLE `user_info` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(50) NOT NULL,
  `age` tinyint(3) unsigned DEFAULT NULL,
  `gender` varchar(10) DEFAULT NULL,
  `student_id` varchar(20) NOT NULL,
  `address` varchar(255) DEFAULT NULL,
  `hobbies` json DEFAULT NULL,
  `weight_kg` decimal(5,2) DEFAULT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_student_id` (`student_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## 阶段四：表结构变更与自动化数据压测

### 4.1 DDL 表结构变更

业务需求变更，需增加 `position` 字段。在主库执行：

```sql
ALTER TABLE user_info ADD COLUMN position VARCHAR(50);
```

> ✅ **预期结果**：在从库执行 `DESC school_db.user_info;`，可看到 `position` 字段已自动同步。

### 4.2 Python 批量写入压测

为防止密码硬编码，先注入环境变量：

```bash
export DB_PASSWORD='YourStrongPassword123!'
```

执行编写好的 `mock_data.py`（使用 Faker 库生成 10,000 条数据并使用 `executemany` 批量提交）。

> ✅ **预期结果**：脚本提示插入成功。主从库执行 `SELECT COUNT(*) FROM user_info;` 均为 10000。

---

## 阶段五：性能调优与索引建设

> **目标**：优化高频的姓名查询。

### 5.1 分析全表扫描

```sql
EXPLAIN SELECT * FROM user_info WHERE name = '彭丽';
```

> **预期结果**：`type` 为 `ALL`，需扫描约 10000 行。

### 5.2 创建并验证索引

```sql
CREATE INDEX idx_name ON user_info(name);
EXPLAIN SELECT * FROM user_info WHERE name = '彭丽';
```

> ✅ **预期结果**：`type` 变为 `ref`，`key` 为 `idx_name`，查询效率提升至毫秒级。

---

## 阶段六：容灾备份与时间点恢复（PITR 核心演练）

> **目标**：模拟数据误删事故，通过全量备份 + Binlog 完美找回数据。

### 6.1 生成全量物理/逻辑备份

```bash
# 模拟每日凌晨的自动备份
mysqldump --single-transaction -u root -p'密码' school_db > /data/mysql/backup/school_db_backup_20260707.sql
```

### 6.2 制造灾难与定位

模拟误操作——删除 ID 为 100 的关键数据：

```sql
DELETE FROM school_db.user_info WHERE id = 100;
```

查找 Binlog 并定位误删除的 Position：

```bash
# 查看当前日志文件并解析
SHOW MASTER STATUS;
mysqlbinlog --base64-output=decode-rows -v /data/mysql/logs/mysql-bin.000001 | grep -C 10 "DELETE"
```

> 假设定位到误操作紧接在 Position `35509324` 之前。

### 6.3 数据恢复执行（踩坑与解决）

⚠️ **遇到的问题与解决方案**：

| 现象描述 | 问题 | 解决方案 |
|:---|:---|:---|
| 库冲突报错 | `Can't create database 'lab_db'; database exists` | 使用 `--database=school_db` 过滤无关库 |
| GTID 校验报错 | `ERROR 1064 (42000)` 及 GTID 警告 | 恢复时使用 `--skip-gtids` 跳过事务链校验 |

**执行终极恢复命令**：

```bash
# 1. 还原至凌晨快照点
mysql -u root -p -e "DROP DATABASE IF EXISTS school_db; CREATE DATABASE school_db;"
mysql -u root -p school_db < /data/mysql/backup/school_db_backup_20260707.sql

# 2. 重放增量日志（精准停止在 35509324 之前）
mysqlbinlog --skip-gtids --stop-position=35509324 --database=school_db /data/mysql/logs/mysql-bin.000001 | mysql -u root -p school_db
```

> ✅ **最终结果验证**：登录数据库执行 `SELECT * FROM school_db.user_info WHERE id = 100;`，数据成功查出，容灾演练完美闭环。

---

## 📎 附录：关键参数速查

| 参数 | 值 | 说明 |
|:---|:---|:---|
| `server-id`（主） | `1` | 主库唯一标识 |
| `server-id`（从） | `2` | 从库唯一标识 |
| `log-bin` | `/data/mysql/logs/mysql-bin` | Binlog 存储路径 |
| `binlog-format` | `ROW` | 行级复制，数据一致性最高 |
| `gtid_mode` | `ON` | 开启 GTID 自动位置同步 |
| `enforce_gtid_consistency` | `ON` | 强制 GTID 一致性 |
| `read_only`（从） | `1` | 从库只读防误写 |

---

## 🔐 安全提醒

1. **生产环境密码**：文档中的示例密码（`YourStrongPassword123!`、`ReplPassword123!`）仅供演示，生产环境必须替换为高强度随机密码。
2. **远程授权收敛**：`root@'%'` 仅限测试环境使用，生产环境应按最小权限原则授权。
3. **备份策略**：建议至少保留 7 天全量备份 + 实时 Binlog 归档至 OSS/S3。
4. **监控告警**：主从延迟超过 60s 应触发告警，定期检查 `SHOW SLAVE STATUS` 中的错误信息。

---

*文档版本：v2.0 | 最后更新：2026-07-07 | 维护人：DBA 团队*
