#version 330

in vec4 fragPosLightSpace;
out vec4 fragColor;

uniform sampler2D shadowMap;

void main() {
    // Transform to [0,1]
    vec3 projCoords = fragPosLightSpace.xyz / fragPosLightSpace.w;
    projCoords = projCoords * 0.5 + 0.5;

    float closestDepth = texture(shadowMap, projCoords.xy).r;
    float currentDepth = projCoords.z;

    float shadow = currentDepth > closestDepth + 0.005 ? 0.5 : 1.0;

    fragColor = vec4(vec3(0.3, 0.6, 0.9) * shadow, 1.0);
}
