#include <jni.h>
#include "safegram/core/version.hpp"

extern "C"
JNIEXPORT jstring JNICALL
Java_com_safegram_app_MainActivity_nativeCoreVersion(JNIEnv* env, jobject /* thiz */) {
    return env->NewStringUTF(safegram::core::version());
}
