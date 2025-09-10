#version 330

in vec4 fragPosLightSpace;
in vec3 normal;
in vec3 fragPos;

out vec4 fragColor;

uniform sampler2D shadowMap;
uniform vec3 lightDir;
// Add this uniform to receive the actual color:
uniform vec4 colDiffuse;  // This is Raylib's standard color uniform

void main() {
    // Shadow lookup
    vec3 projCoords = fragPosLightSpace.xyz / fragPosLightSpace.w;
    projCoords = projCoords * 0.5 + 0.5;

    // Try flipping Y coordinate
    // projCoords.y = 1.0 - projCoords.y;


    // Debug: Show red if coordinates are out of bounds
    if (projCoords.x < 0.0 || projCoords.x > 1.0 ||
        projCoords.y < 0.0 || projCoords.y > 1.0 ||
        projCoords.z < 0.0 || projCoords.z > 1.0) {
        fragColor = vec4(1.0, 0.0, 0.0, 1.0);  // Red for out of bounds
        return;
    }

    float closestDepth = texture(shadowMap, projCoords.xy).r;
    float currentDepth = projCoords.z;
    float bias = 0.005;

    // Instead of:
    // float shadow = (currentDepth - bias > closestDepth) ? 0.5 : 1.0;

    // Use a softer shadow that doesn't make things completely black:
    float shadow = (currentDepth - bias > closestDepth) ? 0.3 : 1.0;

    // Simple diffuse lighting
    vec3 norm = normalize(normal);
    float diff = max(dot(norm, -lightDir), 0.0);

    // Instead of:
    // vec3 baseColor = vec3(0.3, 0.6, 0.9);
    // Then use it:
    vec3 baseColor = colDiffuse.rgb;

    // And change the final calculation:
    // vec3 result = baseColor * diff * shadow;
    vec3 ambient = baseColor * 0.3;  // Add ambient lighting
    vec3 diffuse = baseColor * diff;
    vec3 result = ambient + (diffuse * shadow);

    fragColor = vec4(result, 1.0);
}
