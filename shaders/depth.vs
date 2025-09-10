#version 330

in vec3 vertexPosition;

// Raylib automatically provides these:
uniform mat4 mvpMatrix;  // or try "matrixMVP"

void main() {
    gl_Position = mvpMatrix * vec4(vertexPosition, 1.0);
}
