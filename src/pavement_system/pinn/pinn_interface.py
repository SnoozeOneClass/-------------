"""PINN模型接口 - 输入弯沉曲线，输出路面结构参数"""
from typing import Dict, Any, Optional
import numpy as np
from pathlib import Path
from loguru import logger

# 尝试导入PyTorch
try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    logger.warning("PyTorch未安装")


def _parse_deflection_data(deflection_data: Dict[str, Any]) -> np.ndarray:
    """
    解析弯沉数据为numpy数组

    Args:
        deflection_data: 弯沉数据字典，格式：
            {
                "deflection": {
                    "data": [[距离1, 弯沉1], [距离2, 弯沉2], ...]
                }
            }
            或直接传入data列表

    Returns:
        (N, 2) 形状的numpy数组
    """
    # 兼容不同格式
    if "deflection" in deflection_data:
        data = deflection_data["deflection"].get("data", [])
    elif "data" in deflection_data:
        data = deflection_data["data"]
    else:
        data = deflection_data  # 假设直接就是data列表

    arr = np.array(data)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError(f"弯沉数据格式错误，期望 (N, 2)，实际 {arr.shape}")
    return arr


class PavementMLP(nn.Module):
    """
    路面模量反演MLP模型

    输入特征（11维）:
        [c1, c2, c3, c4, c5, c6, c7, G, e2, h2, h1]
        - c1~c7: 7个测点的弯沉值 (mm)
        - G: 土基模量 (MPa)
        - e2: 基层模量 (MPa)
        - h2: 基层厚度 (m)
        - h1: 面层厚度 (m)

    输出:
        E1: 面层模量预测值 (MPa)

    网络结构:
        Linear(11) -> Linear(128) -> ReLU -> Linear(1)
    """

    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(11, 128),
            nn.ReLU(),
            nn.Linear(128, 1)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: (batch, 11) 输入张量

        Returns:
            (batch, 1) 预测的面层模量
        """
        return self.net(x)


class PavementPINN:
    """
    路面结构参数反演模型（推理用）

    输入（11维）:
        [c1, c2, c3, c4, c5, c6, c7, G, e2, h2, h1]
        - c1~c7: 7个测点的弯沉值 (mm)
        - G: 土基模量 (MPa)
        - e2: 基层模量 (MPa)
        - h2: 基层厚度 (m)
        - h1: 面层厚度 (m)

    输出:
        E1: 面层模量 (MPa)
    """

    def __init__(self, model_path: Optional[str] = None):
        """
        初始化PINN模型

        Args:
            model_path: PyTorch权重文件路径 (.pth/.pt)
                       如果为None，使用随机初始化权重
        """
        if not HAS_TORCH:
            raise ImportError("PyTorch未安装，请先安装: pip install torch")

        self.device = torch.device('cpu')
        self.model = PavementMLP()
        self.model.eval()

        self.model_info = {
            "name": "Pavement-MLP-Inversion",
            "version": "1.0.0",
            "description": "PINN路面面层模量反演模型",
            "input_dim": 11,
            "hidden_dim": 128,
            "output_dim": 1,
            "units": {
                "c1~c7": "mm",
                "G": "MPa",
                "e2": "MPa",
                "h2": "m",
                "h1": "m",
                "E1": "MPa"
            },
            "model_path": model_path,
            "initialized_from": "random"
        }

        if model_path is not None and Path(model_path).exists():
            self._load_weights(model_path)
        else:
            if model_path is not None:
                logger.warning(f"模型文件不存在: {model_path}，使用随机初始化权重")
            logger.info("使用随机初始化权重")

    def _load_weights(self, model_path: str):
        """加载模型权重"""
        try:
            checkpoint = torch.load(model_path, map_location=self.device)

            # 兼容不同的保存格式
            if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                self.model.load_state_dict(checkpoint['model_state_dict'])
            elif isinstance(checkpoint, dict) and 'state_dict' in checkpoint:
                self.model.load_state_dict(checkpoint['state_dict'])
            elif isinstance(checkpoint, nn.Module):
                self.model = checkpoint
            else:
                self.model.load_state_dict(checkpoint)

            self.model.eval()
            self.model_info["initialized_from"] = model_path
            logger.info(f"成功加载模型权重: {model_path}")

        except Exception as e:
            logger.error(f"加载模型权重失败: {e}，使用随机初始化")

    def _preprocess(self, features: np.ndarray) -> torch.Tensor:
        """
        输入特征预处理

        Args:
            features: (11,) 或 (batch, 11) 特征数组

        Returns:
            模型输入Tensor
        """
        if features.ndim == 1:
            features = features.reshape(1, -1)

        x = torch.tensor(features, dtype=torch.float32, device=self.device)
        return x

    def _postprocess(self, outputs: torch.Tensor) -> Dict[str, Any]:
        """
        模型输出后处理

        Args:
            outputs: (batch, 1) 模型输出张量

        Returns:
            路面结构参数字典
        """
        e1_pred = outputs.detach().cpu().numpy().squeeze()

        # 如果是单个样本，返回标量
        if np.isscalar(e1_pred):
            e1_pred = float(e1_pred)
        else:
            e1_pred = e1_pred.tolist()

        return {
            "E1": e1_pred,  # 面层模量 (MPa)
        }

    def predict(
        self,
        c: np.ndarray,
        G: float,
        e2: float,
        h2: float,
        h1: float
    ) -> Dict[str, Any]:
        """
        执行路面面层模量预测

        Args:
            c: (7,) 7个测点的弯沉值 (mm)
            G: 土基模量 (MPa)
            e2: 基层模量 (MPa)
            h2: 基层厚度 (m)
            h1: 面层厚度 (m)

        Returns:
            路面结构参数字典:
            {
                "E1": 面层模量预测值 (MPa),
            }
        """
        # 组装特征向量: [c1, c2, c3, c4, c5, c6, c7, G, e2, h2, h1]
        features = np.concatenate([
            np.array(c, dtype=float),
            np.array([G, e2, h2, h1], dtype=float)
        ])

        if features.shape[0] != 11:
            raise ValueError(f"特征维度错误，期望11维，实际{features.shape[0]}维")

        self.model.eval()
        with torch.no_grad():
            inputs = self._preprocess(features)
            outputs = self.model(inputs)
            return self._postprocess(outputs)


# 全局单例模型（懒加载）
_MODEL_INSTANCE: Optional[PavementPINN] = None


def get_pinn_model(model_path: Optional[str] = None) -> PavementPINN:
    """
    获取PINN模型实例（单例）

    Args:
        model_path: 模型文件路径

    Returns:
        PavementPINN实例
    """
    global _MODEL_INSTANCE
    if _MODEL_INSTANCE is None:
        _MODEL_INSTANCE = PavementPINN(model_path)
    return _MODEL_INSTANCE


def analyze_deflection_curve(
    deflection_data: Dict[str, Any],
    G: float,
    e2: float,
    h2: float,
    h1: float,
    model_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    【统一接口】输入弯沉曲线和已知参数，输出路面结构参数

    使用方式：
        result = analyze_deflection_curve(
            deflection_data={
                "deflection": {
                    "data": [[0, 0], [100, 50], [200, 80], [300, 60], ...]
                }
            },
            G=50,      # 土基模量 (MPa)
            e2=300,    # 基层模量 (MPa)
            h2=0.20,    # 基层厚度 (m)
            h1=0.15,    # 面层厚度 (m)
            model_path="models/pinn_model.pth"
        )

    Args:
        deflection_data: 弯沉数据字典（前7个点用于c1~c7）
        G: 土基模量 (MPa)
        e2: 基层模量 (MPa)
        h2: 基层厚度 (m)
        h1: 面层厚度 (m)
        model_path: PyTorch模型文件路径（可选，不传则随机初始化）

    Returns:
        {
            "status": "success",
            "deflection_curve": [[距离, 弯沉], ...],
            "input_parameters": {
                "c": [...],
                "G": ...,
                "e2": ...,
                "h2": ...,
                "h1": ...
            },
            "pavement_parameters": {
                "E1": 面层模量预测值 (MPa),
            },
            "model_info": {...}
        }
    """
    try:
        # 1. 解析弯沉数据
        deflection_curve = _parse_deflection_data(deflection_data)
        logger.info(f"PINN输入 - 弯沉曲线形状: {deflection_curve.shape}")

        # 2. 提取前7个点的弯沉值作为 c1~c7 (第二列)
        if deflection_curve.shape[0] < 7:
            raise ValueError(f"弯沉数据点数不足，至少需要7个点，当前只有{deflection_curve.shape[0]}个点")

        c = deflection_curve[:7, 1]  # 取前7个点的弯沉值 (mm)
        logger.info(f"提取弯沉特征 c1~c7: {c}")

        # 3. 获取模型并预测
        model = get_pinn_model(model_path)
        pavement_params = model.predict(c, G, e2, h2, h1)

        # 4. 返回结果
        result = {
            "status": "success",
            "deflection_curve": deflection_curve.tolist(),
            "input_parameters": {
                "c": c.tolist(),
                "G": G,
                "e2": e2,
                "h2": h2,
                "h1": h1
            },
            "pavement_parameters": pavement_params,
            "model_info": model.model_info
        }

        logger.info(f"PINN反演完成 - E1预测值: {pavement_params['E1']} MPa")
        return result

    except Exception as e:
        logger.error(f"PINN分析失败: {e}")
        return {
            "status": "error",
            "error": str(e)
        }
