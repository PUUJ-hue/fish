"""功能模块集合。

每个子目录 = 一个功能模块 = 一个主文件夹，对外暴露 ``api.py`` 中的统一接口：

- ``describe()``            模块元信息（代号、标题、主责、task、默认配置）
- ``load_config(path, ov)`` 解析配置（含命令行覆盖）
- ``train(config)``         训练
- ``evaluate(config, weights)`` 评估
- ``export(weights, ...)``  导出

模块之间**不互相 import**；跨模块调度一律通过 ``training/control/run.py`` 调用这些接口。
"""
