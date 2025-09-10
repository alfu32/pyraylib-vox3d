#version 330

in vec3 vertexPosition;
in vec2 vertexTexCoord;

out vec2 fragTexCoord;

uniform mat4 mvp;

void main() {
    // Flip the Y coordinate for render textures
    fragTexCoord = vec2(vertexTexCoord.x, 1.0 - vertexTexCoord.y);
    gl_Position = mvp * vec4(vertexPosition, 1.0);
}