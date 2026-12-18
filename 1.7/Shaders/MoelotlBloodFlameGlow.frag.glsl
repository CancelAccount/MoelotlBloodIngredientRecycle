#version 450

// ============================================================================
// MoelotlBloodFlameGlow — 血煞炉红焰：邻域扩散辉光（RimWorld 1.7 / Waylith）
//
// 输入贴图 1.7/Textures/Moelotl_Glow/MoelotlBloodStove_Glow_Red.png 是无外发光的
// straight-alpha 剪影：RGB 为恒定深血红 #C5020C，alpha 为抗锯齿后的焰形遮罩。
//
// 片元逻辑：
//   1. 取主贴图，body = tex.rgb * bodyCoverage（按 alpha 预乘的深血红焰身）。
//      bodyCoverage = clamp(tex.a * 1.2, 0, 1)：2026-12-18 更换贴图后观感偏淡，
//      略微提升焰身不透明度（饱和到 1），半透明软边与内腔过渡随之更实。
//   2. 以当前像素为中心做 7 圈 × 8 方向的邻域 alpha 采样（半径为 3/6/10/17/27/39/53
//      texel，512 贴图坐标；交替半格相位，避免环状采样走样），得到一层向外
//      平滑衰减的 halo —— 画面不保存这层光，全部实时计算。2026-12-18 由
//      3/7/12/20/32/46/62 收窄约 15%，扩散范围略减，外圈不再铺满画布留白边界。
//   3. halo 只贡献在焰身之外（乘 1 - bodyCoverage）；叠上时间驱动的微弱呼吸/闪烁：
//      _GameSeconds 由 C# 每帧写入，半径 ±4.5%，强度 ±15%（可调）。
//   4. 输出按 alpha 预乘的最终颜色 + alpha=1.0。ShaderDef 的 blendMode=Additive
//      使用 SrcAlpha/One，alpha=1 时即把 outColor.rgb 完整加到场景上。
//
// 采样边界：offset 先 clamp 到 [0,1]；贴图四边均为 0 alpha，最外圈 53 texel
// 在窄方向上会采到边界像素（alpha=0），与萌螈本体炉火光晕同样贴到画布边缘为止。
// 循环内使用 textureLod(..., 0.0)：ShaderDef 注册动态循环时
// 禁止隐式梯度（与 KiiroGumOutline.frag.glsl 相同的 1.7 编译约束）。
// 顶点来自引擎的 Mote.vert.glsl（vUv 已翻转好的 uv0；ST 仍需手动变换）。
// ============================================================================

layout(location = 1) in vec2 vUv;

layout(location = 0) out vec4 outColor;

layout(set = 2, binding = 0) uniform MaterialUniforms
{
    vec4 _Color;        // @color @default = vec4(1.0, 1.0, 1.0, 1.0)
    vec4 _Color2;       // @color @default = vec4(1.0, 1.0, 1.0, 1.0)
    vec4 _MainTex_ST;   // @default = vec4(0.0, 0.0, 1.0, 1.0)
    vec4 _GlowColor;    // @color @default = vec4(1.0, 0.0, 0.0, 1.0)
    float _GlowStrength; // @default = 1.0
    float _GlowRadius;   // @default = 1.0
    float _GlowFlicker;  // @default = 0.15
    float _GameSeconds;  // @default = 0.0
} u;

layout(set = 2, binding = 1) uniform sampler2D _MainTex;

// 8 方向环采样；phase 为方向半格偏置（0.0 / 0.5）用来错开相邻环的方向。
float ringAverage(vec2 uv, vec2 texel, float radiusTexels, float phase)
{
    float sum = 0.0;
    for (int i = 0; i < 8; i++)
    {
        float angle = (float(i) + phase) * 0.78539816339; // 2*pi/8
        vec2 offset = vec2(cos(angle), sin(angle)) * (radiusTexels * texel);
        vec2 sampleUv = clamp(uv + offset, vec2(0.0), vec2(1.0));
        sum += textureLod(_MainTex, sampleUv, 0.0).a;
    }
    return sum * 0.125;
}

void main()
{
    vec2 uv = vUv * u._MainTex_ST.zw + u._MainTex_ST.xy;
    vec4 tex = textureLod(_MainTex, uv, 0.0);

    float coverage = tex.a;
    // 2026-12-18：中心圆点替换版贴图的软边与内腔占比更大，原参数下偏淡；
    // 焰身 alpha 提升 20%（饱和到 1）增加不透明度，halo 遮罩同步使用提升后的 coverage。
    float bodyCoverage = clamp(coverage * 1.2, 0.0, 1.0);
    vec3 body = tex.rgb * bodyCoverage;

    // 动态参数：呼吸让光晕半径轻微起伏，闪烁由两个不同频率的正弦叠加。
    float t = u._GameSeconds;
    float breathe = 1.0 + 0.045 * sin(t * 1.45);
    float pulse = 1.0 + u._GlowFlicker * (0.60 * sin(t * 2.35) + 0.40 * sin(t * 5.90 + 1.7));
    float radius = u._GlowRadius * breathe;

    vec2 texel = 1.0 / vec2(textureSize(_MainTex, 0));

    // 7 圈邻域 alpha 的加权平均；权重和为 0.935。2026-12-16 由 5 圈（最外 28 texel）
    // 扩到 7 圈（最外 62 texel）；2026-12-18 按实机反馈整体收窄约 15%（最外 53 texel），
    // 扩散范围略减，避免 halo 过度冲淡焰身与内腔。
    float halo = 0.0;
    halo += 0.045 * ringAverage(uv, texel, 3.0 * radius, 0.0);
    halo += 0.100 * ringAverage(uv, texel, 6.0 * radius, 0.5);
    halo += 0.150 * ringAverage(uv, texel, 10.0 * radius, 0.0);
    halo += 0.170 * ringAverage(uv, texel, 17.0 * radius, 0.5);
    halo += 0.170 * ringAverage(uv, texel, 27.0 * radius, 0.0);
    halo += 0.160 * ringAverage(uv, texel, 39.0 * radius, 0.5);
    halo += 0.140 * ringAverage(uv, texel, 53.0 * radius, 0.0);

    // 光晕只在焰身外可见（内部保持干净的深血红），并随时间做幅度脉动。
    float haloMask = halo * (1.0 - bodyCoverage) * pulse;
    vec3 emission = body + u._GlowColor.rgb * (u._GlowColor.a * u._GlowStrength * haloMask);
    emission *= u._Color.rgb * u._Color2.rgb;

    // Additive blendState：SrcAlpha / One。输出 alpha=1，RGB 已手动预乘 bodyCoverage。
    outColor = vec4(clamp(emission, 0.0, 1.0), 1.0);
}
