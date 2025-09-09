#version 330

in vec3 vertexPosition;
uniform mat4 mvp;           // Camera MVP
uniform mat4 lightViewProj; // Light MVP

out vec4 fragPosLightSpace;

void main() {
    gl_Position = mvp * vec4(vertexPosition, 1.0);
    fragPosLightSpace = lightViewProj * vec4(vertexPosition, 1.0);
}
