
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
三层路面轴对称 (r-z) 线弹性正问题求解器（有限元法，Q4单元）+ 数据集生成器。

场景（最简但完整可用）：
- 三层路面：层1厚度 h1，层2厚度 h2，层3为半空间（用截断深度 H 近似）
- 材料：各向同性、线弹性、小变形；层间完全连续
- 荷载：圆形加载板半径 a，均布压力 p0 = P/(pi*a^2)，准静态
- 输出：表面 z=0 处，在固定 K 个传感器半径 r_k 的弯沉 d(r_k)（向下为正）

单位：
- 长度：米 (m)
- 模量：帕斯卡 (Pa)
- 荷载：牛顿 (N)
- 位移：米 (m)

依赖：
- numpy
- scipy (sparse)

注意：
- 这是"可运行的最简工程实现"，并非商业级高精度分层弹性专用求解器。
- 你可以通过增大 R/H、加密网格（n_refine_r, nz1/nz2/nz3）做收敛检查。
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix
from scipy.sparse.linalg import spsolve

# 尝试导入matplotlib，设置中文字体
try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True

    def setup_chinese_font():
        """配置matplotlib中文字体（支持Windows/Linux/macOS）"""
        import platform
        system = platform.system()

        if system == "Windows":
            # Windows: 尝试微软雅黑或宋体
            font_names = ["SimHei", "Microsoft YaHei", "SimSun"]
        elif system == "Darwin":
            # macOS: 尝试PingFang SC或Arial Unicode MS
            font_names = ["PingFang SC", "Arial Unicode MS", "Heiti TC"]
        else:
            # Linux: 尝试常见中文字体
            font_names = ["WenQuanYi Micro Hei", "Noto Sans CJK SC", "Source Han Sans SC"]

        # 尝试设置字体
        font_set = False
        for font_name in font_names:
            try:
                plt.rcParams["font.sans-serif"] = [font_name]
                plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题
                font_set = True
                break
            except:
                continue

        if not font_set:
            print("警告: 未找到中文字体，图表中文可能显示为方框")

except ImportError:
    HAS_MATPLOTLIB = False


# ----------------------------
# FEM核心：轴对称Q4单元
# ----------------------------

def axisym_D(E: float, nu: float) -> np.ndarray:
    """轴对称各向同性3D弹性本构矩阵D（4x4），Voigt记号 [rr, zz, tt, rz]。"""
    lam = E * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    mu = E / (2.0 * (1.0 + nu))
    D = np.array(
        [
            [lam + 2 * mu, lam, lam, 0.0],
            [lam, lam + 2 * mu, lam, 0.0],
            [lam, lam, lam + 2 * mu, 0.0],
            [0.0, 0.0, 0.0, mu],
        ],
        dtype=float,
    )
    return D


def shape_Q4(ksi: float, eta: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    [-1,1]^2 双线性四边形形函数。
    节点编号：
      1: (-1,-1), 2: ( 1,-1), 3: ( 1, 1), 4: (-1, 1)
    """
    N = np.array(
        [
            0.25 * (1 - ksi) * (1 - eta),
            0.25 * (1 + ksi) * (1 - eta),
            0.25 * (1 + ksi) * (1 + eta),
            0.25 * (1 - ksi) * (1 + eta),
        ],
        dtype=float,
    )
    dN_dksi = np.array(
        [
            -0.25 * (1 - eta),
            0.25 * (1 - eta),
            0.25 * (1 + eta),
            -0.25 * (1 + eta),
        ],
        dtype=float,
    )
    dN_deta = np.array(
        [
            -0.25 * (1 - ksi),
            -0.25 * (1 + ksi),
            0.25 * (1 + ksi),
            0.25 * (1 - ksi),
        ],
        dtype=float,
    )
    return N, dN_dksi, dN_deta


def element_stiffness_axisym_Q4(rz_nodes: np.ndarray, D: np.ndarray, r_eps: float = 1e-12) -> np.ndarray:
    """
    轴对称Q4单元刚度矩阵（8x8）。
    rz_nodes: (4,2) 数组 [[r1,z1],..]，按Q4节点顺序排列。
    """
    gp = 1.0 / math.sqrt(3.0)
    gauss_pts = [(-gp, -gp), (gp, -gp), (gp, gp), (-gp, gp)]
    Ke = np.zeros((8, 8), dtype=float)

    r = rz_nodes[:, 0]
    z = rz_nodes[:, 1]

    for ksi, eta in gauss_pts:
        N, dN_dksi, dN_deta = shape_Q4(ksi, eta)

        # 雅可比矩阵 J = [[dr/dksi, dr/deta],[dz/dksi, dz/deta]]
        J = np.array(
            [
                [float(np.dot(dN_dksi, r)), float(np.dot(dN_deta, r))],
                [float(np.dot(dN_dksi, z)), float(np.dot(dN_deta, z))],
            ],
            dtype=float,
        )
        detJ = float(np.linalg.det(J))
        if detJ <= 0:
            raise ValueError(f"检测到负/零雅可比行列式: detJ={detJ}。请检查网格排序/质量。")
        invJ = np.linalg.inv(J)

        # dN/dr, dN/dz
        dN = np.vstack((dN_dksi, dN_deta))  # 2x4
        dN_dr_dz = invJ @ dN  # 2x4
        dN_dr = dN_dr_dz[0, :]
        dN_dz = dN_dr_dz[1, :]

        r_gp = float(np.dot(N, r))
        r_gp = max(r_gp, r_eps)  # 避免轴附近除以零

        # 应变-位移矩阵 B (4 x 8): [ε_rr, ε_zz, ε_tt, γ_rz]
        B = np.zeros((4, 8), dtype=float)
        for i in range(4):
            # u_r 列
            B[0, 2 * i] = dN_dr[i]          # ε_rr
            B[2, 2 * i] = N[i] / r_gp       # ε_tt
            B[3, 2 * i] = dN_dz[i]          # γ_rz 来自 u_r 的贡献

            # u_z 列
            B[1, 2 * i + 1] = dN_dz[i]      # ε_zz
            B[3, 2 * i + 1] = dN_dr[i]      # γ_rz 来自 u_z 的贡献

        weight = 1.0  # 2x2 高斯积分权重为1
        Ke += (B.T @ D @ B) * (2.0 * math.pi * r_gp * detJ * weight)

    return Ke


def assemble_structured_mesh(
    r_nodes: np.ndarray,
    z_nodes: np.ndarray,
    mat_of_elem,
) -> Tuple[np.ndarray, np.ndarray, List[Tuple[float, float]]]:
    """
    构建结构化四边形网格和单元材料属性。

    节点编号: nid = i + j*Nr (i为r方向索引，j为z方向索引)

    返回:
    - coords: (Nnodes,2) 节点坐标
    - elems: (Ne,4) 单元连通性（Q4顺序）
    - mats:  长度为Ne的列表，每个元素为 (E,nu)
    """
    Nr = len(r_nodes)
    Nz = len(z_nodes)
    coords = np.zeros((Nr * Nz, 2), dtype=float)

    for j, z in enumerate(z_nodes):
        for i, r in enumerate(r_nodes):
            nid = i + j * Nr
            coords[nid, :] = [float(r), float(z)]

    elems: List[List[int]] = []
    mats: List[Tuple[float, float]] = []

    for j in range(Nz - 1):
        for i in range(Nr - 1):
            n1 = i + j * Nr
            n2 = (i + 1) + j * Nr
            n3 = (i + 1) + (j + 1) * Nr
            n4 = i + (j + 1) * Nr
            elems.append([n1, n2, n3, n4])

            zc = 0.25 * (coords[n1, 1] + coords[n2, 1] + coords[n3, 1] + coords[n4, 1])
            mats.append(mat_of_elem(float(zc)))

    return coords, np.array(elems, dtype=int), mats


def build_pressure_segments(r_nodes: np.ndarray, z_nodes: np.ndarray, a: float, p0: float) -> List[Tuple[int, float]]:
    """
    识别完全在荷载下的顶部边界单元（j=0）(r_right <= a)。
    返回 (elem_id, p0) 列表。
    假设 r_nodes 精确包含 'a'（或在小容差范围内）。
    """
    Nr = len(r_nodes)
    segments: List[Tuple[int, float]] = []
    tol = 1e-12

    # 顶部单元: j=0, e_id = i + 0*(Nr-1) = i
    for i in range(Nr - 1):
        r_right = float(r_nodes[i + 1])
        if r_right <= a + tol:
            segments.append((i, p0))
    return segments


def assemble_global_system(
    coords: np.ndarray,
    elems: np.ndarray,
    mats: List[Tuple[float, float]],
    pressure_segments: List[Tuple[int, float]],
) -> Tuple[csc_matrix, np.ndarray]:
    """
    组装整体刚度矩阵 K 和力向量 f。

    顶部边缘（eta=-1）的压力产生 z 方向节点力。
    """
    nnode = coords.shape[0]
    ndof = 2 * nnode

    rows: List[int] = []
    cols: List[int] = []
    data: List[float] = []
    f = np.zeros(ndof, dtype=float)

    # 刚度组装
    for e_id, conn in enumerate(elems):
        rz = coords[conn, :]  # 4x2
        E, nu = mats[e_id]
        D = axisym_D(float(E), float(nu))
        Ke = element_stiffness_axisym_Q4(rz, D)

        dofs: List[int] = []
        for nid in conn:
            dofs.extend([2 * int(nid), 2 * int(nid) + 1])
        dofs_arr = np.array(dofs, dtype=int)

        rr, cc = np.meshgrid(dofs_arr, dofs_arr, indexing="ij")
        rows.extend(rr.ravel().tolist())
        cols.extend(cc.ravel().tolist())
        data.extend(Ke.ravel().tolist())

    K = coo_matrix((data, (rows, cols)), shape=(ndof, ndof)).tocsc()

    # 压力荷载
    gp = 1.0 / math.sqrt(3.0)
    gauss_1d = [(-gp, 1.0), (gp, 1.0)]
    eta = -1.0  # 参考空间中的顶部边缘

    for e_id, p0 in pressure_segments:
        conn = elems[int(e_id)]
        rz = coords[conn, :]

        for ksi, w in gauss_1d:
            N, dN_dksi, _ = shape_Q4(float(ksi), float(eta))
            r_gp = float(np.dot(N, rz[:, 0]))

            dr_dksi = float(np.dot(dN_dksi, rz[:, 0]))
            dz_dksi = float(np.dot(dN_dksi, rz[:, 1]))
            J_line = math.sqrt(dr_dksi**2 + dz_dksi**2)

            factor = 2.0 * math.pi * r_gp * J_line * float(w)
            # 面力: t_z = -p0
            for a_local in range(4):
                nid = int(conn[a_local])
                f[2 * nid + 1] += float(N[a_local]) * (-float(p0)) * factor

    return K, f


def solve_dirichlet_elimination(
    K: csc_matrix,
    f: np.ndarray,
    fixed_dofs: Sequence[int],
    fixed_values: Optional[Dict[int, float]] = None,
) -> np.ndarray:
    """
    通过消元法求解带Dirichlet边界条件的 Ku=f（推荐，稳定）。
    """
    ndof = K.shape[0]
    fixed = np.array(sorted(set(int(d) for d in fixed_dofs)), dtype=int)

    if fixed_values is None:
        u_fixed = np.zeros(len(fixed), dtype=float)
    else:
        u_fixed = np.array([float(fixed_values.get(int(d), 0.0)) for d in fixed], dtype=float)

    mask = np.ones(ndof, dtype=bool)
    mask[fixed] = False
    free = np.nonzero(mask)[0]

    K_ff = K[free, :][:, free]
    K_fc = K[free, :][:, fixed]
    rhs = f[free] - K_fc @ u_fixed

    u_free = spsolve(K_ff, rhs)

    u = np.zeros(ndof, dtype=float)
    u[free] = u_free
    u[fixed] = u_fixed
    return u


# ----------------------------
# 用户接口：正问题求解器
# ----------------------------

@dataclass
class PavementParams:
    # 弹性模量 (Pa)
    E1: float
    E2: float
    E3: float
    # 泊松比 (-)
    nu1: float
    nu2: float
    nu3: float
    # 层1和层2厚度 (m)
    h1: float
    h2: float
    # 荷载
    P: float   # 总荷载 (N)
    a: float   # 加载板半径 (m)


def solve_pavement_deflection_fem(
    params: PavementParams,
    sensor_r: Sequence[float],
    *,
    R: Optional[float] = None,
    H: Optional[float] = None,
    n_refine_r: int = 30,
    nz1: int = 4,
    nz2: int = 4,
    nz3: int = 10,
) -> np.ndarray:
    """
    使用轴对称有限元法计算传感器半径处的表面弯沉。

    返回:
    - d: (K,) 弯沉数组，单位米（向下为正）
    """
    sensor_r = np.array(sensor_r, dtype=float)
    if sensor_r.min() < 0:
        raise ValueError("sensor_r 必须非负 (r>=0)。")

    # 区域尺寸启发式（来自简单工程实践）
    if R is None:
        R = max(20.0 * params.a, float(sensor_r.max()) * 1.2 + 1e-6)
    if H is None:
        H = max(20.0 * params.a, 10.0 * (params.h1 + params.h2) + 10.0 * params.a)

    # 构建网格：确保包含传感器位置和 a
    r_nodes = build_r_nodes(sensor_r, params.a, R, n_refine=n_refine_r)
    z_nodes = build_z_nodes(params.h1, params.h2, H, nz1=nz1, nz2=nz2, nz3=nz3)
    Nr = len(r_nodes)
    Nz = len(z_nodes)

    z_int1 = params.h1
    z_int2 = params.h1 + params.h2

    def mat_of_elem(zc: float) -> Tuple[float, float]:
        if zc <= z_int1 + 1e-12:
            return (params.E1, params.nu1)
        elif zc <= z_int2 + 1e-12:
            return (params.E2, params.nu2)
        else:
            return (params.E3, params.nu3)

    coords, elems, mats = assemble_structured_mesh(r_nodes, z_nodes, mat_of_elem)

    p0 = params.P / (math.pi * params.a * params.a)
    pressure_segments = build_pressure_segments(r_nodes, z_nodes, params.a, p0)

    K, f = assemble_global_system(coords, elems, mats, pressure_segments)

    # Dirichlet边界条件（最小但稳定）：
    fixed: List[int] = []

    # 对称轴 r=0: u_r = 0
    for j in range(Nz):
        nid = 0 + j * Nr
        fixed.append(2 * nid)  # u_r

    # 底部 z=H: u_r = u_z = 0
    j = Nz - 1
    for i in range(Nr):
        nid = i + j * Nr
        fixed.extend([2 * nid, 2 * nid + 1])

    # 外边界 r=R: u_r = u_z = 0
    i = Nr - 1
    for j in range(Nz):
        nid = i + j * Nr
        fixed.extend([2 * nid, 2 * nid + 1])

    u = solve_dirichlet_elimination(K, f, fixed_dofs=fixed)

    # 提取顶部表面（z=0, j=0）的 uz。确保传感器点在 r_nodes 中。
    d = np.zeros_like(sensor_r)
    for k, r in enumerate(sensor_r):
        idx = int(np.argmin(np.abs(r_nodes - r)))
        if abs(float(r_nodes[idx]) - float(r)) > 1e-8:
            raise ValueError(
                f"传感器 r={r} 未在网格 r_nodes 中找到。"
                f"最近节点 r={r_nodes[idx]}。考虑增加 n_refine_r 或添加传感器点。"
            )
        nid = idx  # 顶部表面 j=0
        uz = u[2 * nid + 1]
        d[k] = -uz  # 向下为正
    return d


def build_r_nodes(sensor_r: np.ndarray, a: float, R: float, n_refine: int = 30) -> np.ndarray:
    """
    构建径向节点，包含传感器位置、a、R，并在 r=0 附近加密。
    """
    sensor_r = np.array(sensor_r, dtype=float)
    pts = set(float(v) for v in sensor_r.tolist() + [0.0, float(a), float(R)])

    # 使用 r = R * s^2 在 0 附近加密
    s = np.linspace(0.0, 1.0, n_refine + 1)
    r_extra = float(R) * (s**2)
    for v in r_extra.tolist():
        pts.add(float(v))

    r_nodes = np.array(sorted(pts), dtype=float)
    # 去重
    tol = 1e-10
    out = [float(r_nodes[0])]
    for v in r_nodes[1:]:
        if abs(float(v) - out[-1]) > tol:
            out.append(float(v))
    return np.array(out, dtype=float)


def build_z_nodes(h1: float, h2: float, H: float, nz1: int = 4, nz2: int = 4, nz3: int = 10) -> np.ndarray:
    """
    构建深度节点，包含层界面：z=0, z=h1, z=h1+h2, z=H。
    """
    z1 = np.linspace(0.0, float(h1), nz1 + 1)
    z2 = np.linspace(float(h1), float(h1 + h2), nz2 + 1)[1:]   # 跳过重复点
    z3 = np.linspace(float(h1 + h2), float(H), nz3 + 1)[1:]
    return np.concatenate([z1, z2, z3], axis=0)


# ----------------------------
# 数据集生成器（可选）
# ----------------------------

def latin_hypercube(n: int, d: int, seed: int = 0) -> np.ndarray:
    """
    简单的拉丁超立方采样，在 [0,1]^d 空间内。
    """
    rng = np.random.default_rng(seed)
    H = np.zeros((n, d), dtype=float)
    for j in range(d):
        perm = rng.permutation(n)
        u = rng.random(n)
        H[:, j] = (perm + u) / n
    return H


def generate_dataset(
    N: int,
    sensor_r: Sequence[float],
    ranges: Dict[str, Tuple[float, float]],
    *,
    seed: int = 0,
    noise_rel: float = 0.0,
    mesh_cfg: Optional[Dict[str, int]] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    使用FEM正问题求解器生成合成数据集。

    ranges 必须包含：
      - E1, E2, E3 单位 Pa
      - nu1, nu2, nu3 无量纲
      - h1, h2 单位 m
      - P 单位 N
      - a 单位 m

    返回:
      X: (N, K+P)  默认 X = [d_norm(1..K), h1, h2, nu1,nu2,nu3, P, a]
      y: (N, 3)    标签 = [logE1, logE2, logE3]
      D: (N, K)    原始弯沉 (m)
    """
    required = ["E1","E2","E3","nu1","nu2","nu3","h1","h2","P","a"]
    for k in required:
        if k not in ranges:
            raise ValueError(f"ranges 缺少键 '{k}'。必需键: {required}")

    K = len(sensor_r)
    # 稳定的采样方式：logE 在对数空间采样，其余线性采样
    # LHS 维度: 3(logE)+3(nu)+2(h)+1(P)+1(a)=10
    Hs = latin_hypercube(N, 10, seed=seed)

    def scale_lin(u: np.ndarray, lo: float, hi: float) -> np.ndarray:
        return lo + u * (hi - lo)

    # logE 使用自然对数采样
    logE1 = scale_lin(Hs[:,0], math.log(ranges["E1"][0]), math.log(ranges["E1"][1]))
    logE2 = scale_lin(Hs[:,1], math.log(ranges["E2"][0]), math.log(ranges["E2"][1]))
    logE3 = scale_lin(Hs[:,2], math.log(ranges["E3"][0]), math.log(ranges["E3"][1]))

    nu1 = scale_lin(Hs[:,3], ranges["nu1"][0], ranges["nu1"][1])
    nu2 = scale_lin(Hs[:,4], ranges["nu2"][0], ranges["nu2"][1])
    nu3 = scale_lin(Hs[:,5], ranges["nu3"][0], ranges["nu3"][1])

    h1  = scale_lin(Hs[:,6], ranges["h1"][0], ranges["h1"][1])
    h2  = scale_lin(Hs[:,7], ranges["h2"][0], ranges["h2"][1])

    P   = scale_lin(Hs[:,8], ranges["P"][0], ranges["P"][1])
    a   = scale_lin(Hs[:,9], ranges["a"][0], ranges["a"][1])

    # 网格配置
    cfg = dict(n_refine_r=30, nz1=4, nz2=4, nz3=10)
    if mesh_cfg:
        cfg.update(mesh_cfg)

    D_raw = np.zeros((N, K), dtype=float)
    X = np.zeros((N, K + 7), dtype=float)  # d_norm K + 7 个参数
    y = np.zeros((N, 3), dtype=float)

    rng = np.random.default_rng(seed + 12345)

    for i in range(N):
        params = PavementParams(
            E1=float(math.exp(logE1[i])),
            E2=float(math.exp(logE2[i])),
            E3=float(math.exp(logE3[i])),
            nu1=float(nu1[i]),
            nu2=float(nu2[i]),
            nu3=float(nu3[i]),
            h1=float(h1[i]),
            h2=float(h2[i]),
            P=float(P[i]),
            a=float(a[i]),
        )
        d = solve_pavement_deflection_fem(params, sensor_r, **cfg)

        if noise_rel > 0:
            d = d * (1.0 + rng.normal(0.0, noise_rel, size=d.shape))

        D_raw[i, :] = d

        # 推荐特征：d_norm = 1e6 * d / P  (相当于 mm/kN，数值尺度更友好)
        d_norm = 1e6 * d / params.P
        X[i, 0:K] = d_norm
        X[i, K:] = np.array([params.h1, params.h2, params.nu1, params.nu2, params.nu3, params.P, params.a], dtype=float)

        y[i, :] = np.array([logE1[i], logE2[i], logE3[i]], dtype=float)

    return X, y, D_raw


# ----------------------------
# 使用示例
# ----------------------------

# =============================================================================
# 整体说明
# =============================================================================
#
# 本文件功能：
#   1. solve_pavement_deflection_fem() - 三层路面轴对称FEM正问题求解器
#      输入：路面参数（模量、厚度、荷载等）
#      输出：弯沉曲线（K个固定传感器点）
#
#   2. generate_dataset() - 生成训练数据集
#      使用拉丁超立方采样在参数空间采样，FEM计算生成 (X, y) 数据对
#
# 固定传感器配置（9个点，单位：米）：
#   sensor_r = [0.0, 0.2, 0.3, 0.45, 0.6, 0.9, 1.2, 1.5, 1.8]
#   对应FWD（落锤式弯沉仪）常见测点布置
#
# =============================================================================

# 固定传感器配置
DEFAULT_SENSOR_R = np.array([0.0, 0.2, 0.3, 0.45, 0.6, 0.9, 1.2, 1.5, 1.8], dtype=float)


def _example_single_run():
    """示例1：单次FEM计算并打印结果"""
    params = PavementParams(
        E1=5000e6, E2=300e6, E3=100e6,
        nu1=0.35, nu2=0.35, nu3=0.45,
        h1=0.10, h2=0.20,
        P=40e3, a=0.15
    )
    d = solve_pavement_deflection_fem(params, DEFAULT_SENSOR_R, n_refine_r=25, nz1=4, nz2=4, nz3=8)
    print("=" * 60)
    print("单次FEM计算结果")
    print("=" * 60)
    print(f"路面参数:")
    print(f"  E1={params.E1/1e6:.1f} MPa, E2={params.E2/1e6:.1f} MPa, E3={params.E3/1e6:.1f} MPa")
    print(f"  h1={params.h1*100:.1f} cm, h2={params.h2*100:.1f} cm")
    print(f"  荷载 P={params.P/1e3:.1f} kN, 半径 a={params.a*100:.1f} cm")
    print()
    print("传感器处弯沉:")
    for r, dd in zip(DEFAULT_SENSOR_R, d):
        print(f"  r={r:4.2f}m -> {dd*1000:6.2f} mm")
    print()


def _example_plot_deflection():
    """示例2：生成并绘制弯沉曲线"""
    if not HAS_MATPLOTLIB:
        print("错误: matplotlib未安装，无法绘图")
        print("请运行: pip install matplotlib")
        return

    # 配置中文字体
    setup_chinese_font()

    # 两组不同的路面参数对比
    params_list = [
        ("状况良好", PavementParams(
            E1=12000e6, E2=1500e6, E3=200e6,
            nu1=0.35, nu2=0.35, nu3=0.40,
            h1=0.15, h2=0.30,
            P=40e3, a=0.15
        )),
        ("状况较差", PavementParams(
            E1=3000e6, E2=500e6, E3=80e6,
            nu1=0.35, nu2=0.35, nu3=0.45,
            h1=0.10, h2=0.20,
            P=40e3, a=0.15
        )),
    ]

    plt.figure(figsize=(10, 6))

    for label, params in params_list:
        d = solve_pavement_deflection_fem(params, DEFAULT_SENSOR_R, n_refine_r=25, nz1=4, nz2=4, nz3=8)
        plt.plot(DEFAULT_SENSOR_R, d * 1000, 'o-', label=label, linewidth=2, markersize=8)

    plt.xlabel('距离荷载中心 r (m)', fontsize=12)
    plt.ylabel('弯沉 d (0.01mm)', fontsize=12)
    plt.title('三层路面弯沉盆曲线对比', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=12)
    plt.tight_layout()
    plt.show()


def _example_generate_dataset():
    """示例3：生成训练数据集"""
    ranges = {
        # 弹性模量 (Pa)
        "E1": (500e6, 30000e6),     # 面层：500MPa ~ 30GPa
        "E2": (100e6, 15000e6),     # 基层：100MPa ~ 15GPa
        "E3": (20e6,  5000e6),       # 土基：20MPa ~ 5GPa
        # 泊松比
        "nu1": (0.25, 0.45),
        "nu2": (0.25, 0.45),
        "nu3": (0.30, 0.49),
        # 厚度 (m)
        "h1": (0.03, 0.20),          # 面层：3cm ~ 20cm
        "h2": (0.05, 0.50),          # 基层：5cm ~ 50cm
        # 荷载
        "P": (30e3, 70e3),           # 30kN ~ 70kN
        "a": (0.12, 0.18),           # 12cm ~ 18cm
    }

    print("=" * 60)
    print("生成训练数据集")
    print("=" * 60)
    print(f"传感器点数: {len(DEFAULT_SENSOR_R)}")
    print(f"参数范围:")
    for k, v in ranges.items():
        print(f"  {k:4s}: {v[0]:.2e} ~ {v[1]:.2e}")
    print()

    X, y, D = generate_dataset(
        N=50,  # 生成50条作为演示，实际训练建议 10000~100000
        sensor_r=DEFAULT_SENSOR_R,
        ranges=ranges,
        seed=42,
        noise_rel=0.02,  # 加2%的随机噪声模拟实测数据
        mesh_cfg=dict(n_refine_r=25, nz1=4, nz2=4, nz3=8),
    )
    np.savez("pavement_dataset.npz", X=X, y=y, D=D, sensor_r=DEFAULT_SENSOR_R)
    print(f"已保存: pavement_dataset.npz")
    print(f"  X shape: {X.shape}  (输入特征)")
    print(f"  y shape: {y.shape}  (标签: logE1, logE2, logE3)")
    print(f"  D shape: {D.shape}  (原始弯沉)")
    print()


if __name__ == "__main__":
    # 运行示例（取消注释需要的）
    # _example_single_run()           # 示例1：单次计算
    _example_plot_deflection()    # 示例2：绘制弯沉曲线
    # _example_generate_dataset()   # 示例3：生成数据集

