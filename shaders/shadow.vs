#version 330

in vec3 vertexPosition;
in vec3 vertexNormal;

uniform mat4 mvp;
uniform mat4 matModel;
uniform mat4 lightViewProj;

out vec4 fragPosLightSpace;
out vec3 normal;
out vec3 fragPos;

void main() {
    vec4 worldPos = matModel * vec4(vertexPosition, 1.0);
    fragPos = worldPos.xyz;
    normal = mat3(transpose(inverse(matModel))) * vertexNormal;

    gl_Position = mvp * vec4(vertexPosition, 1.0);
    fragPosLightSpace = lightViewProj * worldPos;

}
