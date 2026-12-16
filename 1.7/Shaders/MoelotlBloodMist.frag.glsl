#version 450

// ============================================================================
// MoelotlBloodMist — 血煞炉装填时抛出的血红雾团（RimWorld 1.7 / Waylith GLSL）
//
// 【这个 shader 在做什么】
//   给一个只有 0.5 秒生命的 Fleck（飘浮特效粒子）画上"翻涌的血雾"。雾的轮廓
//   来自一张径向软遮罩贴图，而"烟丝、翻滚、流向"全部是运行时用噪声算出来的，
//   没有任何序列帧或烘焙动画贴图。
//
// 【输入】
//   1. 贴图 1.7/Textures/Moelotl_Fleck/MoelotlBloodMist.png（256x256）
//      RGB 恒为深血红 #7E0C18，alpha 是径向软遮罩 (1 - r)^1.15（越靠边越透明）。
//      所以贴图只负责"圆形的雾团范围"，不负责纹理细节。
//   2. 顶点阶段（Mote.vert.glsl）传来的 vUv、vColor、vInstColor。
//   3. 材质 uniform：_Color（非实例化时的染色）、_MainTex_ST（uv 变换）、
//      _GameSeconds（引擎全局时钟，与内置 MoteGlowFlicker 同名同源）。
//
// 【片元主流程】（按 main() 中的执行顺序）
//   1. 采样主贴图，取 mask = tex.a 作为雾团的"基础覆盖范围"。
//   2. 把以画面中心为原点的 UV 做旋转 + 上移，得到随时间流动的采样坐标 q。
//   3. 湍流 / 域扭曲（domain warp）：
//        - wa、wb  两层低频 FBM 噪声，作为"风"去偏移采样坐标；
//        - n       被扭曲后的主 FBM 噪声，决定雾的浓淡结构；
//        - wisp    一层高频 FBM，给雾加细碎的丝状变化。
//   4. turb = clamp(1 - |n - 0.48| * 3.3, 0, 1)
//      把 n 的"接近 0.48 等值线"的部分凸出来，形成血丝般的亮带，远离处变深色空腔。
//   5. density = mask * (0.15 + 0.85*turb) * (0.70 + 0.30*wisp)
//      alpha    = clamp(density * 1.2, 0, 0.95)
//      形状 = 遮罩 × 湍流主结构 × 高频细节；上限 0.95 避免完全不透明、保留柔和感。
//   6. 颜色：在贴图底色基础上按湍流强度提亮并叠加一点暖色，做出"深红阴影 → 鲜红高光"。
//   7. 输出 = vec4(rgb, alpha) * tint * vColor。
//      tint：INSTANCED 时取每实例颜色 vInstColor，否则取材质 _Color。
//      vColor.a：FleckDef 的 fadeOutTime=0.5 淡出写在这里，必须乘，否则雾团会硬切消失
//      （内置 TransparentPostLight 也这样做）。
//
// 【性能提示】
//   wa、wb、n、wisp 共调用 4 次 fbm，每次 fbm 4 个八度 × 每次 valueNoise 4 次 hash，
//   即每像素约 64 次 hash。对 256x256 的小粒子完全可接受；若要加八度或层数需留意开销。
//
// 渲染状态见 1.7/Defs/ShaderDefs/MoelotlBloodMist.xml：
//   transparent=true（alpha blend）、depthWrite=false、renderQueue=3150。
// 顶点来自 Mote.vert.glsl：vColor、vUv、vInstColor（renderInstanced=true 时
// 需要 InstanceTransforms.glsl / InstanceColors.glsl 两个 include）。
// ============================================================================

#ifdef INSTANCED
#include "InstanceTransforms.glsl"
#include "InstanceColors.glsl"
#endif

// ---- 顶点阶段输入（location 必须与顶点 shader 的 layout 一一对应）----
layout(location = 0) in vec4 vColor;     // 粒子顶点色；.a 携带 Fleck 淡出进度
layout(location = 1) in vec2 vUv;        // 顶点 shader 已翻转好的 uv0；仍需做 _MainTex_ST
layout(location = 2) in vec4 vInstColor; // 每实例颜色（仅 INSTANCED 时有效）

// ---- 片元输出 ----
layout(location = 0) out vec4 outColor;  // 最终 RGBA；alpha blend 下 a 控制透明度

// ---- 材质参数（set=2, binding=0 是 Waylith 约定的材质 uniform 槽位）----
layout(set = 2, binding = 0) uniform MaterialUniforms
{
    vec4 _Color;        // @color @default = vec4(1.0, 1.0, 1.0, 1.0)，非实例化时整体染色
    vec4 _MainTex_ST;   // @default = vec4(0.0, 0.0, 1.0, 1.0)：xy=平移(offset)，zw=缩放(scale)
    float _GameSeconds; // 引擎全局时钟（秒），驱动旋转/上移/翻涌；Fleck 只活 0.5 秒
} u;

// ---- 主贴图：256x256 径向软遮罩（RGB 深血红 #7E0C18，A 决定圆形范围）----
layout(set = 2, binding = 1) uniform sampler2D _MainTex;

// hash21：把二维格点坐标哈希成一个 [0,1) 的伪随机数。
// 不查纹理，纯算术实现，用于给 valueNoise 的每个整数格点分配一个"随机高度"。
// 参数 p：任意二维坐标（通常是取整后的格点索引）；返回：确定性伪随机值，范围 [0,1)。
float hash21(vec2 p)
{
    // 先乘一组无理数般的系数打散格点，再取小数部分并混入点积，最后再取小数。
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

// valueNoise：二维"值噪声"（value noise）。
// 做法：把坐标分成整数格子，四个角各取一个随机值，再用平滑插值在格子内过渡。
// 与随机白噪点相比，它的输出在空间上是连续、平滑的，才能当作"云/雾"的底噪。
// 参数 p：采样坐标（越小结构越大）；返回：平滑噪声值，范围 [0,1]。
float valueNoise(vec2 p)
{
    vec2 i = floor(p); // 左下角整数格点坐标
    vec2 f = fract(p); // 格内的小数坐标 [0,1)
    // 平滑曲线 f*f*(3-2f)：在 0 和 1 处导数为 0，避免格子边界出现明显接缝。
    vec2 u = f * f * (3.0 - 2.0 * f);
    // 取四个格点的随机高度。
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    // 先在 x 方向插值，再在 y 方向插值（双线性平滑插值）。
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// fbm：分形布朗运动（Fractal Brownian Motion），把多层不同频率的 valueNoise 叠加。
// 每一层（八度）：振幅减半、频率约翻倍，并旋转一个角度打散格子方向性；
// 高频小振幅的层负责细节，低频大振幅的层负责大块形状。
// 参数 p：采样坐标；返回：4 层叠加值，理论范围 [0, 0.9375]（振幅和 0.5+0.25+0.125+0.0625）。
float fbm(vec2 p)
{
    float sum = 0.0;
    float amp = 0.5; // 第一层振幅
    // 近似 36.87° 的旋转矩阵，避免每层网格轴都对齐产生方块感。
    const mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
    for (int i = 0; i < 4; i++)
    {
        sum += amp * valueNoise(p);
        p = rot * p * 2.03 + vec2(7.1, 3.7); // 下一层：旋转 + 频率×2.03 + 平移错开
        amp *= 0.5;                          // 下一层振幅减半
    }
    return sum;
}

void main()
{
    // ---- 1. 主贴图采样：得到雾团基础遮罩 mask ----
    // 按本管线约定（与内置 TransparentPostLight 一致）：.zw 是缩放，.xy 是平移。
    vec2 uv = vUv * u._MainTex_ST.zw + u._MainTex_ST.xy;
    vec4 tex = texture(_MainTex, uv);
    float mask = tex.a; // 径向软遮罩：内部 1，向外平滑衰减到 0

    // ---- 2. 染色来源：实例化时每个粒子可用自己的颜色，非实例化时用材质 _Color ----
#ifdef INSTANCED
    vec4 tint = vInstColor;
#else
    vec4 tint = u._Color;
#endif

    // ---- 3. 把 UV 换成以画面中心为原点、范围 [-1,1] 的坐标 c ----
    float t = u._GameSeconds;
    vec2 c = (uv - 0.5) * 2.0;

    // 让采样坐标 q 随时间旋转并向上平移：
    //   旋转角速度 0.22 rad/s（约 12.6°/s）；q.y 减去 t*0.10 使噪声图案整体上升。
    float ca = cos(t * 0.22);
    float sa = sin(t * 0.22);
    vec2 q = vec2(ca * c.x - sa * c.y, sa * c.x + ca * c.y); // 旋转后的坐标
    q.y -= t * 0.10;                                         // 向上漂移

    // ---- 4. 域扭曲 + 主噪声 + 高频细节 ----
    // wa / wb：两层很低频的 FBM（再减 0.5 变成以 0 为中心的正负偏移，约 ±0.45），
    //           相当于两个方向上的"风场"，并且各自随时间缓慢移动；
    //           它们不直接决定明暗，而是用来扰动后面主噪声的采样坐标。
    float wa = fbm(q * 3.0 + vec2(1.7, -t * 0.20)) - 0.5;
    float wb = fbm(q * 3.2 + vec2(-4.1, 9.3 - t * 0.30)) - 0.5;
    // 用 wa / wb 弯曲采样坐标（系数 1.2 控制扭曲强度），再叠加整体上移与轻微漂移。
    vec2 warped = vec2(q.x * 4.8 + wa * 1.2, q.y * 4.8 + wb * 1.2 - t * 0.40);
    // n：扭曲后的主 FBM（中频），值在 ~0.48 附近起伏，决定雾的浓淡结构。
    float n = fbm(warped);
    // wisp：更高频的细节 FBM（频率 8.5），沿反方向缓慢移动，给雾补充细碎丝缕。
    float wisp = fbm(vec2(q.x * 8.5 + 13.7 + t * 0.35, q.y * 8.5 + 4.2 - t * 0.55));

    // ---- 5. 由噪声得到密度与透明度 ----
    // turb：以 n≈0.48 为中心的"脊状"提取。
    //       |n-0.48| 越小 turb 越接近 1（形成一条条亮带/血丝），越远越接近 0（暗空腔）。
    //       乘以 3.3 控制亮带的宽度：系数越大，亮带越窄。
    float turb = clamp(1.0 - abs(n - 0.48) * 3.3, 0.0, 1.0);
    // 基础密度 = 圆形遮罩 × (15% 保底 + 85% 湍流主结构) × (70% 保底 + 30% 高频细节)。
    // 两个 0.15 / 0.30 的保底让雾不会出现完全断裂的死黑区。
    float density = mask * (0.15 + 0.85 * turb) * (0.70 + 0.30 * wisp);
    // 提高整体浓度；上限 0.95 保留一点通透感，避免像实心贴片。
    float alpha = clamp(density * 1.2, 0.0, 0.95);

    // ---- 6. 颜色：深红阴影 → 鲜红高光 ----
    // hi：把 (1 - turb*0.5)（范围 0.5~1.0）经 smoothstep 映射到 [0,1] 的柔和亮度权重。
    float hi = smoothstep(0.22, 0.80, 1.0 - turb * 0.5);
    // 在贴图底色（深血红）上按 hi 提亮，并叠加少量暖红（约 +0.06R/+0.015G）模拟"新鲜血液"光泽。
    vec3 rgb = tex.rgb * (0.55 + 0.90 * hi) + vec3(0.06, 0.015, 0.015) * hi;
    rgb = clamp(rgb, 0.0, 1.0);

    // ---- 7. 合成输出 ----
    // tint 提供整体染色，vColor.a 提供 Fleck 生命期淡出（fadeOutTime=0.5）——
    // 两者都会同时乘到 alpha 上，与内置 TransparentPostLight 的做法一致。
    vec4 result = vec4(rgb, alpha) * tint * vColor;
    if (result.a <= 0.001) // alpha 几乎为 0 的像素直接丢弃，省掉无意义的混合
        discard;
    outColor = clamp(result, 0.0, 1.0);
}
