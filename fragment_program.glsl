#version 330

uniform sampler2D densityTex;
uniform sampler2D angleTex;
uniform vec2 resolution;

in vec2 fragCoord;
out vec4 outColor;

// Convertir HSV a RGB
vec3 hsv2rgb(float h, float s, float v) {
    float c = v * s;
    float x = c * (1.0 - abs(mod(h * 6.0, 2.0) - 1.0));
    float m = v - c;
    vec3 rgb;
    if (h < 1.0/6.0) rgb = vec3(c, x, 0);
    else if (h < 2.0/6.0) rgb = vec3(x, c, 0);
    else if (h < 3.0/6.0) rgb = vec3(0, c, x);
    else if (h < 4.0/6.0) rgb = vec3(0, x, c);
    else if (h < 5.0/6.0) rgb = vec3(x, 0, c);
    else rgb = vec3(c, 0, x);
    return rgb + vec3(m);
}

void main()
{
    // Coordenadas de textura (0..1)
    vec2 uv = (gl_FragCoord.xy) / resolution;

    float dens = texture(densityTex, uv).r;   // [0,1]
    float ang  = texture(angleTex, uv).r;     // [0,1]

    if (dens <= 0.0) {
        outColor = vec4(0.0, 0.0, 0.0, 1.0); // fondo negro
    } else {
        float h = ang;                       // matiz = dirección
        float s = 0.4 + 0.6 * dens;          // saturación según densidad
        float v = 0.8 + 0.2 * dens;          // brillo
        vec3 rgb = hsv2rgb(h, s, v);
        outColor = vec4(rgb, 1.0);
    }
}
