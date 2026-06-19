package com.milkflow.payments;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

@RestController
@RequestMapping("/api")
public class JavaPaymentBackendExample {
    private final PaymentService payments = new PaymentService();

    @GetMapping("/admin/personal-bank-account")
    public AdminBankAccount getAdminBank() {
        return payments.getAdminBank();
    }

    @PostMapping("/admin/personal-bank-account")
    public ResponseEntity<?> saveAdminBank(@RequestBody AdminBankAccount account) {
        payments.saveAdminBank(account);
        return ResponseEntity.ok(Map.of("success", true, "message", "Admin bank account saved"));
    }

    @PostMapping("/payment/create")
    public PaymentIntent createPayment(@RequestBody CreatePaymentRequest request) {
        return payments.createPayment(request);
    }

    @GetMapping("/payment/{paymentId}/scan")
    public PaymentIntent scanPayment(@PathVariable String paymentId) {
        return payments.getPayment(paymentId);
    }

    @PostMapping("/payment/{paymentId}/verify")
    public ResponseEntity<?> verifyPayment(@PathVariable String paymentId) {
        payments.verifyPayment(paymentId);
        return ResponseEntity.ok(Map.of("success", true, "message", "Payment verified"));
    }
}

class PaymentService {
    private AdminBankAccount adminBank = new AdminBankAccount("", "", "", "admin@upi");
    private final Map<String, PaymentIntent> paymentStore = new ConcurrentHashMap<>();

    AdminBankAccount getAdminBank() {
        return adminBank;
    }

    void saveAdminBank(AdminBankAccount account) {
        if (isBlank(account.bankAccount()) || isBlank(account.ifsc()) || isBlank(account.accountHolder())) {
            throw new IllegalArgumentException("Bank account, IFSC, and holder name are required");
        }
        if (!account.ifsc().matches("^[A-Z]{4}0[A-Z0-9]{6}$")) {
            throw new IllegalArgumentException("Invalid IFSC code");
        }
        adminBank = account;
    }

    PaymentIntent createPayment(CreatePaymentRequest request) {
        String paymentId = UUID.randomUUID().toString();
        String reference = "TXN-" + Instant.now().toEpochMilli();
        String upiUri = buildUpiUri(adminBank.upiId(), adminBank.accountHolder(), request.amount(), reference);
        PaymentIntent intent = new PaymentIntent(
                paymentId,
                request.customerId(),
                request.orderId(),
                request.method(),
                request.amount(),
                reference,
                adminBank.upiId(),
                adminBank.accountHolder(),
                adminBank.bankAccount(),
                adminBank.ifsc(),
                upiUri,
                "pending"
        );
        paymentStore.put(paymentId, intent);
        return intent;
    }

    PaymentIntent getPayment(String paymentId) {
        PaymentIntent intent = paymentStore.get(paymentId);
        if (intent == null) throw new IllegalArgumentException("Payment not found");
        return intent;
    }

    void verifyPayment(String paymentId) {
        PaymentIntent intent = getPayment(paymentId);
        paymentStore.put(paymentId, intent.withStatus("completed"));
        // In production, update customer/admin wallet balances in one database transaction here.
    }

    private String buildUpiUri(String upiId, String payeeName, BigDecimal amount, String reference) {
        return "upi://pay?pa=" + enc(upiId)
                + "&pn=" + enc(payeeName)
                + "&am=" + amount
                + "&cu=INR"
                + "&tn=" + enc(reference)
                + "&tr=" + enc(reference)
                + "&mc=MILK001";
    }

    private String enc(String value) {
        return URLEncoder.encode(value == null ? "" : value, StandardCharsets.UTF_8);
    }

    private boolean isBlank(String value) {
        return value == null || value.trim().isEmpty();
    }
}

record AdminBankAccount(String bankAccount, String ifsc, String accountHolder, String upiId) {}

record CreatePaymentRequest(String customerId, String orderId, BigDecimal amount, String method) {}

record PaymentIntent(
        String paymentId,
        String customerId,
        String orderId,
        String method,
        BigDecimal amount,
        String transactionReference,
        String upiId,
        String accountHolder,
        String bankAccount,
        String ifsc,
        String upiUri,
        String status
) {
    PaymentIntent withStatus(String newStatus) {
        return new PaymentIntent(paymentId, customerId, orderId, method, amount, transactionReference,
                upiId, accountHolder, bankAccount, ifsc, upiUri, newStatus);
    }
}
