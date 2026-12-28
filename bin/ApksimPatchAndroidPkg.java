// Offline bytecode patch: pre-register the "android" system package in
// apksim's ShadowSimPackageManager so getPackageInfo("android", ...) stops
// throwing NameNotFoundException (RetroMusic batch2 death, FAILOVER.md).
//
// Constructor of ShadowSimPackageManager is just super(); we append
// branch-free straight-line code before RETURN, so no new stack-map frames
// are needed and every other method/class is copied byte-for-byte:
//   addPackage("android");
//   PackageInfo pi = getInternalMutablePackageInfo("android");
//   pi.versionCode = Build.VERSION.SDK_INT;
//   pi.versionName = Build.VERSION.RELEASE;
//   pi.applicationInfo.flags |= ApplicationInfo.FLAG_SYSTEM (1);
// applySignatures() already no-ops for non-own packages (javap-verified).
//
// Usage: java -cp <asm.jar> bin/ApksimPatchAndroidPkg.java <in.jar> <out.jar>
// Original jar is never modified; mount the output over
// /opt/apksim/work/apksim.jar via APKSIM_PATCH_JAR in bin/apksim-bwrap.
// Patched jar mtime > app.aot makes the launcher skip the AOT cache and
// the CDS key includes jar stat, so stale caches cannot shadow the patch.
import java.io.*;
import java.nio.file.*;
import java.util.zip.*;
import org.objectweb.asm.*;

public class ApksimPatchAndroidPkg {
    static final String TARGET = "dev/apksim/health/ShadowSimPackageManager.class";
    static final String OWNER = "dev/apksim/health/ShadowSimPackageManager";

    public static void main(String[] args) throws Exception {
        Path in = Path.of(args[0]), out = Path.of(args[1]);
        int entries = 0, patched = 0;
        try (ZipInputStream zis = new ZipInputStream(Files.newInputStream(in));
             ZipOutputStream zos = new ZipOutputStream(Files.newOutputStream(out))) {
            ZipEntry e;
            while ((e = zis.getNextEntry()) != null) {
                byte[] data = zis.readAllBytes();
                if (e.getName().equals(TARGET)) { data = patch(data); patched++; }
                ZipEntry ne = new ZipEntry(e.getName());
                ne.setTime(e.getTime());
                zos.putNextEntry(ne);
                zos.write(data);
                zos.closeEntry();
                entries++;
            }
        }
        if (patched != 1) throw new IllegalStateException("target class not found once: " + patched);
        System.out.println("entries=" + entries + " patched=" + patched + " out=" + out);
    }

    static byte[] patch(byte[] orig) {
        ClassReader cr = new ClassReader(orig);
        ClassWriter cw = new ClassWriter(cr, 0); // keep original frames/maxs, bumped manually
        ClassVisitor cv = new ClassVisitor(Opcodes.ASM9, cw) {
            @Override public MethodVisitor visitMethod(int acc, String name, String desc,
                                                       String sig, String[] ex) {
                MethodVisitor mv = super.visitMethod(acc, name, desc, sig, ex);
                if (!name.equals("<init>") || !desc.equals("()V")) return mv;
                return new MethodVisitor(Opcodes.ASM9, mv) {
                    boolean done = false;
                    @Override public void visitInsn(int op) {
                        if (op == Opcodes.RETURN && !done) {
                            done = true;
                            // this.addPackage("android")
                            visitVarInsn(Opcodes.ALOAD, 0);
                            visitLdcInsn("android");
                            visitMethodInsn(Opcodes.INVOKEVIRTUAL, OWNER, "addPackage",
                                    "(Ljava/lang/String;)V", false);
                            // pi = this.getInternalMutablePackageInfo("android")
                            visitVarInsn(Opcodes.ALOAD, 0);
                            visitLdcInsn("android");
                            visitMethodInsn(Opcodes.INVOKEVIRTUAL, OWNER,
                                    "getInternalMutablePackageInfo",
                                    "(Ljava/lang/String;)Landroid/content/pm/PackageInfo;", false);
                            // pi.versionCode = Build.VERSION.SDK_INT
                            visitInsn(Opcodes.DUP);
                            visitFieldInsn(Opcodes.GETSTATIC, "android/os/Build$VERSION",
                                    "SDK_INT", "I");
                            visitFieldInsn(Opcodes.PUTFIELD, "android/content/pm/PackageInfo",
                                    "versionCode", "I");
                            // pi.versionName = Build.VERSION.RELEASE
                            visitInsn(Opcodes.DUP);
                            visitFieldInsn(Opcodes.GETSTATIC, "android/os/Build$VERSION",
                                    "RELEASE", "Ljava/lang/String;");
                            visitFieldInsn(Opcodes.PUTFIELD, "android/content/pm/PackageInfo",
                                    "versionName", "Ljava/lang/String;");
                            // pi.applicationInfo.flags |= FLAG_SYSTEM (1)
                            visitFieldInsn(Opcodes.GETFIELD, "android/content/pm/PackageInfo",
                                    "applicationInfo", "Landroid/content/pm/ApplicationInfo;");
                            visitInsn(Opcodes.DUP);
                            visitFieldInsn(Opcodes.GETFIELD, "android/content/pm/ApplicationInfo",
                                    "flags", "I");
                            visitInsn(Opcodes.ICONST_1);
                            visitInsn(Opcodes.IOR);
                            visitFieldInsn(Opcodes.PUTFIELD, "android/content/pm/ApplicationInfo",
                                    "flags", "I");
                        }
                        super.visitInsn(op);
                    }
                    @Override public void visitMaxs(int maxStack, int maxLocals) {
                        super.visitMaxs(Math.max(maxStack, 4), maxLocals);
                    }
                };
            }
        };
        cr.accept(cv, 0);
        return cw.toByteArray();
    }
}
