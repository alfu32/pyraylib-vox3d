#version 330
in vec2 fragTexCoord;
out vec4 fragColor;
uniform sampler2D texture0;
uniform float blurSize;

void main() {
    vec2 texelSize = 1.0 / textureSize(texture0, 0);
    vec4 result = vec4(0.0);

    // Horizontal blur weights (Gaussian)
    float weights[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);

    result += texture(texture0, fragTexCoord) * weights[0];
    for(int i = 1; i < 5; i++) {
        result += texture(texture0, fragTexCoord + vec2(texelSize.x * i * blurSize, 0.0)) * weights[i];
        result += texture(texture0, fragTexCoord - vec2(texelSize.x * i * blurSize, 0.0)) * weights[i];
    }

    fragColor = result;
}