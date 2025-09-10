#version 330

in vec4 fragPosLightSpace;
in vec3 normal;
in vec3 fragPos;

out vec4 fragColor;

uniform sampler2D shadowMap;
uniform vec3 lightDir;

void main() {
    // Shadow lookup
    vec3 projCoords = fragPosLightSpace.xyz / fragPosLightSpace.w;
    projCoords = projCoords * 0.5 + 0.5;

    float closestDepth = texture(shadowMap, projCoords.xy).r;
    float currentDepth = projCoords.z;
    float bias = 0.005;

    float shadow = (currentDepth - bias > closestDepth) ? 0.5 : 1.0;

    // Simple diffuse lighting
    vec3 norm = normalize(normal);
    float diff = max(dot(norm, -lightDir), 0.0);

    vec3 baseColor = vec3(0.3, 0.6, 0.9);
    vec3 result = baseColor * diff * shadow;

    fragColor = vec4(result, 1.0);
}
