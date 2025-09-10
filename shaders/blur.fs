#version 330

in vec2 fragTexCoord;
out vec4 fragColor;

uniform sampler2D texture0;
uniform float blurSize;

void main() {
    vec2 texelSize = 1.0 / textureSize(texture0, 0);
    vec4 result = vec4(0.0);

    // Simple 3x3 box blur
    for (int x = -1; x <= 1; x++) {
        for (int y = -1; y <= 1; y++) {
            vec2 offset = vec2(float(x), float(y)) * texelSize * blurSize;
            result += texture(texture0, fragTexCoord + offset);
        }
    }

    fragColor = result / 9.0; // Average of 9 samples
}