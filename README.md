# 食品工厂生产管理系统

本项目是本地运行的 Windows 桌面应用，使用 Python、PySide6、SQLite 和 openpyxl。

## 安装依赖

建议使用 Python 3.11、3.12 或 3.13。当前 PySide6 在部分 Python 3.14 环境下可能没有可安装的 wheel。

```powershell
pip install -r requirements.txt
```

## 启动

```powershell
python main.py
```

首次启动会在程序目录自动创建 `factory_production.db`。

## 项目结构

```text
main.py                  程序入口
app/config.py            路径、颜色等全局配置
app/main_window.py       主窗口和页面路由
app/db/database.py       SQLite 初始化和数据库访问
app/pages/home.py        主页
app/pages/production.py  生产数量录入
app/pages/packaging.py   生产核对
app/pages/maintenance.py 数据库维护
app/pages/reports.py     报表查询
app/ui/styles.py         统一样式
app/ui/helpers.py        导入、导出、表格、提示框等通用工具
app/utils/dates.py       日期工具
```

## 打包为单文件 EXE

```powershell
pip install pyinstaller
pyinstaller --noconsole --onefile --name 食品工厂生产管理系统 main.py
```

打包结果位于 `dist` 目录。
