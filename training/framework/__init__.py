"""共享训练内核（YOLO26）。

这里只放**与业务无关**的通用能力：配置结构与校验、类别契约、随机种子、环境信息、
训练/评估/导出循环、数据格式转换。

三个功能模块（``modules/classification``、``modules/segmentation``、``modules/underwater``）
以只读方式使用本内核，模块之间不互相 import；调度统一由 ``control/run.py`` 负责。
"""
